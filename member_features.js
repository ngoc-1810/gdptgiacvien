(() => {
  const byId = (id) => document.getElementById(id);
  const labels = { present: 'Có', excused: 'Vắng', absent: 'Vắng0' };
  const vietnamDate = () => new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Asia/Ho_Chi_Minh', year: 'numeric', month: '2-digit', day: '2-digit',
  }).format(new Date());
  const formatNoticeTime = (raw) => {
    if (!raw) return '';
    const iso = raw.includes('T') ? raw : `${raw.replace(' ', 'T')}Z`;
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return raw;
    return new Intl.DateTimeFormat('vi-VN', {
      timeZone: 'Asia/Ho_Chi_Minh', dateStyle: 'short', timeStyle: 'short',
    }).format(date);
  };
  let currentUser = null;
  let trackingId = null;
  let shownNoticeFor = null;
  const initialNoticeId = Number(new URLSearchParams(location.search).get('id')) || null;
  let activeNoticeId = initialNoticeId;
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
    if (open) activeNoticeId = null;
    const userId = currentUser.id;
    const version = ++noticeVersion;
    const { notices: items } = await api('/api/notices');
    if (currentUser?.id !== userId || version !== noticeVersion) return;
    const unread = items.filter((item) => !item.read).length;
    const count = byId('notice-count');
    count.textContent = String(unread);
    count.hidden = !unread;
    const firstUnread = unread && currentUser.role !== 'admin' && shownNoticeFor !== userId;
    if (firstUnread) shownNoticeFor = userId;
    const dialog = byId('notice-dialog');
    const markAllBtn = byId('notice-mark-all');
    if (markAllBtn) markAllBtn.hidden = !unread;
    const inboxList = byId('inbox-list');
    const isInboxPage = document.body.dataset.page === 'inbox';
    const renderListInto = (container, onSelect) => {
      container.replaceChildren();
      if (!items.length) {
        container.textContent = 'Chưa có thông báo.';
        return;
      }
      items.forEach((item) => {
        const article = element('article', '', 'notice-item');
        const titleBtn = element('button', item.title, 'notice-title-btn');
        titleBtn.type = 'button';
        if (!item.read) titleBtn.classList.add('is-unread');
        titleBtn.addEventListener('click', () => onSelect(item));
        article.append(titleBtn);
        const timeText = formatNoticeTime(item.created_at);
        if (timeText) article.append(element('p', timeText, 'notice-date'));
        container.append(article);
      });
    };
    const renderInboxDetail = (item) => {
      activeNoticeId = item.id;
      inboxList.replaceChildren();
      const back = element('button', '← Quay lại hộp thư', 'btn btn-secondary btn-sm notice-detail-back');
      back.type = 'button';
      back.addEventListener('click', () => {
        activeNoticeId = null;
        renderListInto(inboxList, renderInboxDetail);
      });
      const detail = element('article', '', 'notice-detail');
      detail.append(element('h3', item.title));
      const timeText = formatNoticeTime(item.created_at);
      if (timeText) detail.append(element('p', timeText, 'notice-date'));
      detail.append(element('p', item.body));
      if (!item.read) {
        const mark = element('button', 'Đánh dấu đã đọc', 'btn btn-secondary btn-sm');
        mark.type = 'button';
        mark.addEventListener('click', () => action(async () => {
          await api('/api/notices/read', { id: item.id });
          item.read = 1;
          await notices();
          renderInboxDetail(item);
        }, 'notice-message'));
        detail.append(mark);
      }
      inboxList.append(back, detail);
    };
    if (inboxList && isInboxPage) {
      const activeItem = activeNoticeId !== null ? items.find((item) => item.id === activeNoticeId) : null;
      if (activeItem) renderInboxDetail(activeItem);
      else renderListInto(inboxList, renderInboxDetail);
    }
    if (!open && !firstUnread && !dialog.open) return;
    if (isInboxPage) return;
    const list = byId('notice-list');
    renderListInto(list, (item) => {
      dialog.close();
      location.href = `?trang=hop-thu-thong-bao&id=${item.id}`;
    });
    if (!dialog.open) dialog.showModal();
  }

  byId('notice-mark-all')?.addEventListener('click', () => action(async () => {
    await api('/api/notices/read', { all: true });
    byId('notice-dialog')?.close();
    await notices();
  }, 'notice-message'));

  async function tracking(id = null) {
    const owner = currentUser?.id;
    const version = ++trackingVersion;
    const query = id ? `?id=${id}` : '';
    const { members, huynhTruong = [], today, sessionDates = [] } = await api(`/api/tracking${query}`);
    if (currentUser?.id !== owner || trackingVersion !== version) return;
    trackingId = id;
    const list = byId('tracking-list');
    const htSection = byId('tracking-ht-section');
    const htList = byId('tracking-ht-list');
    const profile = byId('tracking-profile');
    list.hidden = Boolean(id);
    if (htSection) htSection.hidden = Boolean(id);
    profile.hidden = !id;
    byId('tracking-summary').textContent = id ? today : [
      today,
      `Có mặt: ${members.filter((member) => member.today === 'present').length}`,
      `Vắng: ${members.filter((member) => member.today === 'excused' || member.today === 'absent').length}`,
    ].join(' · ');
    if (!id) {
      const formatDate = (iso) => {
        const [y, m, d] = iso.split('-');
        return d && m && y ? `${d}/${m}/${y}` : iso;
      };
      const renderTable = (container, rows, emptyText, colTitle) => {
        container.replaceChildren();
        if (!rows.length) {
          container.textContent = emptyText;
          return;
        }
        const wrap = element('div', '', 'tracking-table-wrap');
        const table = element('table', '', 'tracking-table');
        const thead = document.createElement('thead');
        const headRow = document.createElement('tr');
        headRow.append(element('th', colTitle), element('th', 'Ngành'));
        sessionDates.forEach((d) => headRow.append(element('th', formatDate(d))));
        thead.append(headRow);
        const tbody = document.createElement('tbody');
        rows.forEach((member) => {
          const tr = document.createElement('tr');
          const nameCell = document.createElement('td');
          const nameBtn = element('button', member.full_name, 'tracking-name-btn');
          nameBtn.type = 'button';
          nameBtn.addEventListener('click', () => action(() => tracking(member.id)));
          nameCell.append(nameBtn);
          tr.append(nameCell, element('td', member.branch));
          sessionDates.forEach((d) => {
            const status = member.attendance?.[d] || '';
            tr.append(element('td', labels[status] || ''));
          });
          tbody.append(tr);
        });
        table.append(thead, tbody);
        wrap.append(table);
        container.append(wrap);
      };
      renderTable(list, members, 'Chưa có đoàn sinh.', 'Đoàn sinh');
      if (htList) renderTable(htList, huynhTruong, 'Chưa có huynh trưởng.', 'Huynh trưởng');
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

  form('check-in-form', '/api/attendance', 'member-message', (data) => ({ ...data, status: 'present' }));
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
  byId('notice-open').addEventListener('click', () => {});
  if (byId('tracking-open')) {
    byId('tracking-open').addEventListener('click', () => action(async () => {
      const panel = byId('tracking-panel');
      if (!panel.hidden) {
        panel.hidden = true;
        return;
      }
      await tracking();
      panel.hidden = !currentUser;
    }));
  }

  window.gdptMembers = {
    vietnamDate,
    refreshTracking: () => action(() => tracking()),
    update(user) {
      const changed = currentUser?.id !== user?.id;
      currentUser = user;
      if (changed || !user) byId('member-tools').hidden = true;
      byId('member-attendance').hidden = !['doan_sinh', 'huynh_truong', 'admin'].includes(user?.role);
      byId('staff-tools').hidden = document.body.dataset.page !== 'notices'
        || !['admin', 'huynh_truong'].includes(user?.role);
      byId('set-password-form').closest('details').hidden = !user;
      const curPwInput = byId('set-password-form')?.elements?.currentPassword;
      if (curPwInput) {
        const hideOldPw = user?.role === 'admin';
        curPwInput.required = !hideOldPw;
        curPwInput.closest('label').hidden = hideOldPw;
      }
      const newPwInput = byId('set-password-form')?.elements?.password;
      if (newPwInput) newPwInput.minLength = user?.role === 'admin' ? 1 : 6;
      if (changed) {
        shownNoticeFor = null;
        byId('tracking-panel').hidden = document.body.dataset.page !== 'tracking';
        byId('tracking-list').replaceChildren();
        byId('tracking-profile').replaceChildren();
        byId('notice-list').replaceChildren();
        byId('notice-count').hidden = true;
        byId('member-message').textContent = '';
        if (byId('notice-dialog').open) byId('notice-dialog').close();
      }
      if (user) notices().catch(() => {});
      if (document.body.dataset.page === 'tracking' && ['admin', 'huynh_truong'].includes(user?.role)) {
        byId('tracking-panel').hidden = false;
        tracking(trackingId).catch(() => {});
      }
    },
  };
  byId('check-in-form').elements.date.defaultValue = vietnamDate();
  byId('leave-form').elements.date.min = vietnamDate();
  byId('signup-birth').max = vietnamDate();
  setInterval(() => {
    if (currentUser && !byId('tracking-page').hidden && !byId('tracking-panel').hidden && !document.hidden) {
      tracking(trackingId).catch(() => {});
    }
  }, 10000);
})();
