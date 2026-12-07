(() => {
  const byId = (id) => document.getElementById(id);
  const labels = { present: 'Có', excused: 'Vắng', absent: 'Vắng0' };
  const vietnamDate = () => new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Asia/Ho_Chi_Minh', year: 'numeric', month: '2-digit', day: '2-digit',
  }).format(new Date());
  let currentUser = null;
  let trackingId = null;
  let shownNoticeFor = null;
  let noticeVersion = 0;
  let trackingVersion = 0;

  async function api(path, payload) {
    const options = payload === undefined ? {} : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
    };
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Không thể thực hiện yêu cầu.');
    return data;
  }

  function element(tag, text, className) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  async function action(work, target = 'member-message') {
    const message = byId(target);
    try {
      const result = await work();
      if (result?.message) message.textContent = result.message;
    } catch (error) {
      if (message) message.textContent = error.message;
    }
  }

  async function notices(open = false) {
    if (!currentUser) return;
    const userId = currentUser.id;
    const version = ++noticeVersion;
    const { notices: items } = await api('/api/notices');
    if (currentUser?.id !== userId || version !== noticeVersion) return;
    const unread = items.filter((item) => !item.read).length;
    const count = byId('notice-count');
    count.textContent = String(unread);
    count.hidden = !unread;
    const firstUnread = unread && shownNoticeFor !== userId;
    if (firstUnread) shownNoticeFor = userId;
    const dialog = byId('notice-dialog');
    if (!open && !firstUnread && !dialog.open) return;
    const list = byId('notice-list');
    list.replaceChildren();
    if (!items.length) list.textContent = 'Chưa có thông báo.';
    items.forEach((item) => {
      const article = element('article', '', 'notice-item');
      article.append(element('h3', item.title), element('p', item.body));
      if (!item.read) {
        const mark = element('button', 'Đánh dấu đã đọc', 'btn btn-secondary btn-sm');
        mark.type = 'button';
        mark.addEventListener('click', () => action(async () => {
          await api('/api/notices/read', { id: item.id });
          await notices();
        }, 'notice-message'));
        article.append(mark);
      }
      list.append(article);
    });
    if (!dialog.open) dialog.showModal();
  }

  async function tracking(id = null) {
    const owner = currentUser?.id;
    const version = ++trackingVersion;
    const query = id ? `?id=${id}` : '';
    const { members, today } = await api(`/api/tracking${query}`);
    if (currentUser?.id !== owner || trackingVersion !== version) return;
    trackingId = id;
    const list = byId('tracking-list');
    const profile = byId('tracking-profile');
    list.hidden = Boolean(id);
    profile.hidden = !id;
    byId('tracking-summary').textContent = id ? today : [
      today,
      `Có mặt: ${members.filter((member) => member.today === 'present').length}`,
      `Vắng: ${members.filter((member) => member.today === 'excused' || member.today === 'absent').length}`,
    ].join(' · ');
    if (!id) {
      list.replaceChildren();
      if (!members.length) list.textContent = 'Chưa có đoàn sinh.';
      members.forEach((member) => {
        const row = element('button', '', 'tracking-row');
        row.type = 'button';
        const initials = member.full_name.split(/\s+/).slice(-2).map((word) => Array.from(word)[0]).join('').toUpperCase();
        row.append(element('span', initials, 'member-avatar'), element('strong', member.full_name),
          element('span', member.branch), element('span', labels[member.today] || '—'));
        row.addEventListener('click', () => action(() => tracking(member.id)));
        list.append(row);
      });
      return;
    }
    const [member] = members;
    const back = element('button', 'Về danh sách', 'btn btn-secondary');
    back.type = 'button';
    back.addEventListener('click', () => action(() => tracking()));
    const excel = element('a', 'Xuất Excel đoàn sinh này', 'btn btn-secondary');
    excel.href = `/api/tracking/export?id=${member.id}`;
    const edit = element('button', 'Chỉnh sửa thông tin', 'btn btn-secondary');
    edit.type = 'button';
    edit.addEventListener('click', () => profile.dispatchEvent(new CustomEvent('gdpt:edit-member', {
      detail: {
        id: member.id, fullName: member.full_name, phapDanh: member.phap_danh,
        birthDate: member.birth_date, phone: member.phone, age: member.age, role: 'doan_sinh',
      },
    })));
    const history = element('ul', '', 'attendance-history');
    member.schedule.forEach((entry) => {
      const parts = [entry.date, labels[entry.status] || 'Sắp tới'];
      if (entry.reason) parts.push(entry.reason);
      history.append(element('li', parts.join(' · ')));
    });
    profile.replaceChildren(back, excel, edit, element('h4', member.full_name), element('p', [
      member.branch, member.phap_danh && `Pháp danh ${member.phap_danh}`,
      member.birth_date || `${member.age} tuổi`, member.phone,
    ].filter(Boolean).join(' · ')), element('h5', 'Lịch sinh hoạt'), history);
  }

  function form(id, path, target, transform = (data) => data) {
    const node = byId(id);
    node.addEventListener('submit', (event) => {
      event.preventDefault();
      action(async () => {
        const result = await api(path, transform(Object.fromEntries(new FormData(node))));
        node.reset();
        return result;
      }, target);
    });
  }

  form('leave-form', '/api/attendance', 'member-message', (data) => ({ ...data, status: 'excused' }));
  form('notice-form', '/api/notices', 'member-message');
  form('set-password-form', '/api/auth/set-password', 'member-message');
  const fragment = location.hash.slice(1);
  const proof = fragment.startsWith('google-recovery=') ? fragment.split('=')[1] : '';
  form('recover-form', '/api/auth/recover', 'recover-message', (data) => ({ ...data, googleToken: proof }));
  if (proof) {
    history.replaceState(null, '', location.pathname + location.search);
    byId('recover-dialog').showModal();
  }
  byId('check-in').addEventListener('click', () => action(() => api('/api/attendance', { status: 'present' })));
  byId('notice-open').addEventListener('click', () => action(() => notices(true)));
  byId('tracking-open').addEventListener('click', () => action(async () => {
    const panel = byId('tracking-panel');
    if (!panel.hidden) {
      panel.hidden = true;
      return;
    }
    await tracking();
    panel.hidden = !currentUser;
  }));

  window.gdptMembers = {
    vietnamDate,
    refreshTracking: () => action(() => tracking()),
    update(user) {
      const changed = currentUser?.id !== user?.id;
      currentUser = user;
      if (changed || !user) byId('member-tools').hidden = true;
      byId('member-attendance').hidden = !['doan_sinh', 'huynh_truong'].includes(user?.role);
      byId('staff-tools').hidden = document.body.dataset.page !== 'notices'
        || !['admin', 'huynh_truong'].includes(user?.role);
      byId('set-password-form').closest('details').hidden = !user || user.passwordSet;
      if (changed) {
        shownNoticeFor = null;
        byId('tracking-panel').hidden = true;
        byId('tracking-list').replaceChildren();
        byId('tracking-profile').replaceChildren();
        byId('notice-list').replaceChildren();
        byId('notice-count').hidden = true;
        byId('member-message').textContent = '';
        if (byId('notice-dialog').open) byId('notice-dialog').close();
      }
      if (user) notices().catch(() => {});
    },
  };
  byId('leave-form').elements.date.min = vietnamDate();
  byId('signup-birth').max = vietnamDate();
  setInterval(() => {
    if (currentUser && !byId('staff-tools').hidden && !byId('tracking-panel').hidden && !document.hidden) {
      tracking(trackingId).catch(() => {});
    }
  }, 10000);
})();
