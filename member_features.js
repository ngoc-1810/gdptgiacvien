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
  let trackingMonth = vietnamDate().slice(0, 7);
  const isStaff = () => ['huynh_truong', 'admin'].includes(currentUser?.role);
  const pageName = () => document.body.dataset.page;

  async function apiDelete(path) {
    const response = await fetch(path, { method: 'DELETE', credentials: 'same-origin' });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || 'Không thể xóa.');
    return data;
  }

  function deleteButton(label, confirmText, work) {
    const btn = element('button', label, 'btn btn-secondary btn-sm btn-danger');
    btn.type = 'button';
    btn.addEventListener('click', async (event) => {
      event.stopPropagation();
      if (!window.confirm(confirmText)) return;
      btn.disabled = true;
      try {
        await work();
      } catch (error) {
        window.alert(error.message);
        btn.disabled = false;
      }
    });
    return btn;
  }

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
        if (isStaff() && container === inboxList) {
          article.append(deleteButton('Xóa thông báo', `Xóa thông báo "${item.title}"?`, async () => {
            await apiDelete(`/api/notices?id=${item.id}`);
            await notices();
          }));
        }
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
      if (isStaff()) {
        detail.append(deleteButton('Xóa thông báo', `Xóa thông báo "${item.title}"?`, async () => {
          await apiDelete(`/api/notices?id=${item.id}`);
          activeNoticeId = null;
          await notices();
        }));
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

  const formatVnDate = (iso) => {
    const [y, m, d] = iso.split('-');
    return d && m && y ? `${d}/${m}/${y}` : iso;
  };

  /* Bảng điểm danh: mỗi cột là một buổi; showWeek = hiện nhãn "Tuần 1, Tuần 2" */
  function renderTrackingTable(container, rows, sessionDates, emptyText, colTitle, showWeek) {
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
    sessionDates.forEach((d) => {
      const th = element('th', '');
      if (showWeek) th.append(element('small', `Tuần ${Math.ceil(Number(d.slice(8, 10)) / 7)}`, 'week-label'), document.createElement('br'));
      th.append(formatVnDate(d));
      headRow.append(th);
    });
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
        const cell = element('td', labels[status] || '', status ? `att-${status}` : '');
        if (member.reasons?.[d]) cell.title = member.reasons[d];
        tr.append(cell);
      });
      tbody.append(tr);
    });
    table.append(thead, tbody);
    wrap.append(table);
    container.append(wrap);
  }

  /* Tìm lại bảng điểm danh: từ ngày ... đến ngày ..., lọc theo ngành */
  async function trackingRange() {
    const from = byId('tracking-from-date').value;
    const to = byId('tracking-to-date').value;
    const nganh = byId('tracking-nganh').value;
    const status = byId('tracking-range-status');
    const exportLink = byId('tracking-range-export');
    if (!from || !to) {
      status.textContent = 'Vui lòng chọn đủ từ ngày và đến ngày.';
      return;
    }
    const params = new URLSearchParams({ from, to });
    if (nganh) params.set('nganh', nganh);
    const { members = [], huynhTruong = [], sessionDates = [], from: realFrom, to: realTo } = await api(`/api/tracking?${params}`);
    const rows = [...members, ...huynhTruong];
    status.textContent = `Từ ${formatVnDate(realFrom)} đến ${formatVnDate(realTo)} · ${sessionDates.length} buổi sinh hoạt · ${rows.length} người`;
    exportLink.href = `/api/tracking/export?${params}`;
    exportLink.hidden = !rows.length;
    renderTrackingTable(byId('tracking-range-list'), rows, sessionDates, 'Không có ai trong ngành này.', 'Họ và tên', false);
  }

  async function tracking(id = null) {
    const owner = currentUser?.id;
    const version = ++trackingVersion;
    const query = id ? `?id=${id}` : `?month=${encodeURIComponent(trackingMonth)}`;
    const { members, huynhTruong = [], today, sessionDates = [], month } = await api(`/api/tracking${query}`);
    if (currentUser?.id !== owner || trackingVersion !== version) return;
    trackingId = id;
    const list = byId('tracking-list');
    const dsSection = byId('tracking-ds-section');
    const htSection = byId('tracking-ht-section');
    const htList = byId('tracking-ht-list');
    const profile = byId('tracking-profile');
    const searchSection = byId('tracking-search-section');
    if (dsSection) dsSection.hidden = Boolean(id);
    else list.hidden = Boolean(id);
    if (htSection) htSection.hidden = Boolean(id);
    if (searchSection) searchSection.hidden = Boolean(id);
    profile.hidden = !id;
    if (!id && month) {
      const [mY, mM] = month.split('-');
      const monthText = `tháng ${Number(mM)}/${mY}`;
      byId('tracking-month-label').textContent = `Đang xem bảng ${monthText} · ${sessionDates.length} buổi sinh hoạt`;
      const exportDs = byId('tracking-export-ds');
      const exportHt = byId('tracking-export-ht');
      if (exportDs) {
        exportDs.href = `/api/tracking/export?role=doan_sinh&month=${month}`;
        exportDs.textContent = `Xuất Excel đoàn sinh (${monthText})`;
      }
      if (exportHt) {
        exportHt.href = `/api/tracking/export?role=huynh_truong&month=${month}`;
        exportHt.textContent = `Xuất Excel huynh trưởng (${monthText})`;
      }
    }
    byId('tracking-summary').textContent = id ? today : [
      `Hôm nay ${today}`,
      `Có mặt: ${members.filter((member) => member.today === 'present').length}`,
      `Vắng: ${members.filter((member) => member.today === 'excused' || member.today === 'absent').length}`,
    ].join(' · ');
    if (!id) {
      renderTrackingTable(list, members, sessionDates, 'Chưa có đoàn sinh.', 'Đoàn sinh', true);
      if (htList) renderTrackingTable(htList, huynhTruong, sessionDates, 'Chưa có huynh trưởng.', 'Huynh trưởng', true);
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
        node.dispatchEvent(new CustomEvent('gdpt:saved'));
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

  /* Theo dõi đoàn sinh: chọn từ ngày → đến ngày (và ngành) → hiện bảng bên dưới */
  const trackingMonthForm = byId('tracking-month-form');
  if (trackingMonthForm) {
    byId('tracking-from-date').value = `${vietnamDate().slice(0, 7)}-01`;
    byId('tracking-to-date').value = vietnamDate();
    trackingMonthForm.addEventListener('submit', (event) => {
      event.preventDefault();
      action(trackingRange, 'tracking-range-status');
    });
  }

  /* Điểm danh sinh hoạt: Huynh trưởng / Admin điểm danh cho đoàn sinh */
  const staffAttendanceForm = byId('staff-attendance-form');
  const staffAttendanceDate = byId('staff-attendance-date');
  const STAFF_STATUS = [
    ['present', 'Có mặt'],
    ['excused', 'Vắng có phép'],
    ['absent', 'Vắng không phép'],
  ];
  let staffAttendanceVersion = 0;

  async function loadStaffAttendance() {
    if (!isStaff() || !staffAttendanceDate) return;
    const date = staffAttendanceDate.value || vietnamDate();
    const status = byId('staff-attendance-status');
    const listEl = byId('staff-attendance-list');
    const version = ++staffAttendanceVersion;
    const data = await api(`/api/tracking?month=${date.slice(0, 7)}`);
    if (version !== staffAttendanceVersion) return;
    // Chỉ điểm danh đoàn sinh (Huynh trưởng có bảng riêng trong Theo dõi)
    const members = data.members.filter((m) => m.role === 'doan_sinh');
    listEl.replaceChildren();
    if (!members.length) {
      listEl.textContent = 'Chưa có đoàn sinh.';
      return;
    }
    const GROUPS = ['Oanh Vũ Nam', 'Oanh Vũ Nữ', 'Thiếu Nam', 'Thiếu Nữ', 'Thanh Nam', 'Thanh Nữ'];
    const OTHER = 'Chưa rõ ngành / giới tính';
    const grouped = new Map([...GROUPS, OTHER].map((name) => [name, []]));
    members.forEach((member) => {
      grouped.get(GROUPS.includes(member.branch) ? member.branch : OTHER).push(member);
    });
    for (const [groupName, groupMembers] of grouped) {
    if (!groupMembers.length) continue;
    listEl.append(element('h4', `${groupName} (${groupMembers.length})`, 'staff-att-group-title'));
    const wrap = element('div', '', 'tracking-table-wrap');
    const table = element('table', '', 'tracking-table');
    const head = document.createElement('tr');
    head.append(element('th', 'Đoàn sinh'), element('th', 'Ngành'), element('th', 'Trạng thái'), element('th', 'Điểm danh'));
    const thead = document.createElement('thead');
    thead.append(head);
    const tbody = document.createElement('tbody');
    groupMembers.forEach((member) => {
      const tr = document.createElement('tr');
      const current = member.attendance?.[date] || '';
      const stateCell = element('td', current ? (STAFF_STATUS.find(([k]) => k === current)?.[1] || '') : 'Chưa điểm danh',
        current ? `att-${current}` : '');
      const actions = element('td', '', 'staff-att-actions');
      // Nút gọn: Có / Phép / Phép0 (cột Trạng thái vẫn ghi đầy đủ)
      const SHORT = { present: 'Có', excused: 'Phép', absent: 'Phép0' };
      STAFF_STATUS.forEach(([key, label]) => {
        const btn = element('button', SHORT[key], `btn staff-att-btn ${current === key ? 'btn-primary' : 'btn-secondary'}`);
        btn.type = 'button';
        btn.title = label;
        btn.setAttribute('aria-label', `${label}: ${member.full_name}`);
        btn.addEventListener('click', async () => {
          btn.disabled = true;
          try {
            const result = await api('/api/attendance', { userId: member.id, date, status: key });
            status.textContent = `${member.full_name}: ${result.message}`;
            await loadStaffAttendance();
          } catch (error) {
            status.textContent = `${member.full_name}: ${error.message}`;
            btn.disabled = false;
          }
        });
        actions.append(btn);
      });
      tr.append(element('td', member.full_name), element('td', member.branch), stateCell, actions);
      tbody.append(tr);
    });
    table.append(thead, tbody);
    wrap.append(table);
    listEl.append(wrap);
    }
  }

  if (staffAttendanceForm) {
    const todayIso = vietnamDate();
    const lastSunday = new Date(`${todayIso}T00:00:00Z`);
    lastSunday.setUTCDate(lastSunday.getUTCDate() - lastSunday.getUTCDay());
    staffAttendanceDate.value = lastSunday.toISOString().slice(0, 10);
    staffAttendanceDate.max = vietnamDate();
    staffAttendanceForm.addEventListener('submit', (event) => {
      event.preventDefault();
      byId('staff-attendance-status').textContent = '';
      loadStaffAttendance().catch((error) => { byId('staff-attendance-status').textContent = error.message; });
    });
  }

  /* Thêm thông báo và sự kiện: danh sách để xóa */
  async function loadManageLists() {
    if (!isStaff() || pageName() !== 'staff-announcements') return;
    const noticesList = byId('manage-notices-list');
    const eventsList = byId('manage-events-list');
    const [{ notices: noticeItems }, { events }] = await Promise.all([api('/api/notices'), api('/api/admin/calendar')]);
    noticesList.replaceChildren();
    if (!noticeItems.length) noticesList.textContent = 'Chưa có thông báo.';
    noticeItems.forEach((item) => {
      const row = element('div', '', 'manage-row');
      const info = element('div', '');
      info.append(element('strong', item.title), element('p', formatNoticeTime(item.created_at), 'notice-date'));
      // Giờ lưu là UTC: đổi sang ngày Việt Nam trước khi so
      const raw = String(item.created_at || '');
      const vn = new Date(raw.includes('T') ? raw : `${raw.replace(' ', 'T')}Z`);
      row.dataset.date = Number.isNaN(vn.getTime()) ? ''
        : new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', day: '2-digit', month: '2-digit', year: 'numeric' }).format(vn);
      row.append(info, deleteButton('Xóa', `Xóa thông báo "${item.title}"?`, async () => {
        const result = await apiDelete(`/api/notices?id=${item.id}`);
        byId('manage-notices-status').textContent = result.message;
        await loadManageLists();
        notices().catch(() => {});
      }));
      noticesList.append(row);
    });
    eventsList.replaceChildren();
    if (!events.length) eventsList.textContent = 'Chưa có sự kiện nào trong lịch.';
    events.forEach((ev) => {
      const row = element('div', '', 'manage-row');
      const info = element('div', '');
      const [y, m, d] = ev.eventDate.split('-');
      row.dataset.date = `${d}/${m}/${y}`;
      info.append(element('strong', ev.title),
        element('p', [`${d}/${m}/${y}`, ev.timeRange, ev.location].filter(Boolean).join(' · '), 'notice-date'));
      row.append(info, deleteButton('Xóa', `Xóa sự kiện "${ev.title}" ngày ${d}/${m}/${y}?`, async () => {
        const result = await apiDelete(`/api/admin/calendar?id=${ev.id}`);
        byId('manage-events-status').textContent = result.message;
        await loadManageLists();
      }));
      eventsList.append(row);
    });
    applyManageFilter('notices');
    applyManageFilter('events');
  }
  // Lọc danh sách xoá theo ngày/tháng/năm (gõ 7/12/2026, 07/12, 12/2026, 2026…)
  function applyManageFilter(kind) {
    const input = byId(`manage-${kind}-filter`);
    const list = byId(`manage-${kind}-list`);
    if (!input || !list) return;
    const parts = input.value.trim().split(/[\/\-.\s]+/).filter(Boolean).map((p) => p.replace(/^0+(?=\d)/, ''));
    let shown = 0;
    list.querySelectorAll('.manage-row').forEach((row) => {
      const date = (row.dataset.date || '').split('/').map((p) => p.replace(/^0+(?=\d)/, ''));
      // Khớp liên tiếp từ cuối: "12/2026" khớp tháng/năm, "7/12" khớp ngày/tháng, "2026" khớp năm
      let ok = !parts.length;
      if (parts.length && parts.length <= 3) {
        for (let start = 0; start + parts.length <= 3 && !ok; start += 1) {
          ok = parts.every((p, i) => date[start + i] === p);
        }
      }
      row.hidden = !ok;
      if (ok) shown += 1;
    });
    let empty = list.querySelector('.manage-empty');
    if (!shown && list.querySelector('.manage-row')) {
      if (!empty) { empty = element('p', 'Không có mục nào trong ngày này.', 'manage-empty muted-note'); list.append(empty); }
    } else empty?.remove();
  }
  ['notices', 'events'].forEach((kind) => byId(`manage-${kind}-filter`)?.addEventListener('input', () => applyManageFilter(kind)));
  document.addEventListener('gdpt:calendar-changed', () => loadManageLists().catch(() => {}));
  byId('notice-form')?.addEventListener('gdpt:saved', () => loadManageLists().catch(() => {}));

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
        const hideOldPw = !user?.passwordSet;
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
      if (changed && pageName() === 'notices' && isStaff()) {
        loadStaffAttendance().catch(() => {});
      }
      if (changed && pageName() === 'staff-announcements' && isStaff()) {
        loadManageLists().catch(() => {});
      }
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
