/**
 * Gia Đình Phật Tử Giác Viên — Tập lệnh tương tác, Lịch đầu trang & Phân tầng 3 cấp
 */

(() => {
  'use strict';

  const IS_FILE_PROTOCOL = window.location.protocol === 'file:';
  const TODAY_ISO = '2026-12-06';

  const EMBLEM_PARTS = {
    'tinh-tan': {
      group: '5 Cánh Trên · Năm Hạnh Tu',
      position: 'Cánh chính giữa cao nhất',
      title: 'Hạnh Tinh Tấn',
      exemplar: 'Biểu tượng: Đức Bổn Sư Thích Ca Mâu Ni',
      description:
        'Cánh giữa vươn cao và nhọn thẳng nhất, nhắc nhở đoàn sinh GĐPT Giác Viên luôn siêng năng tu học, dấn thân bền bỉ trên con đường đạo và bổn phận làm người.',
      practice:
        'Đi sinh hoạt đều đặn mỗi sáng Chủ nhật tại Chùa Viên Giác, kiên trì hoàn thành các bậc học và không nản chí trước thử thách.',
    },
    'hy-xa': {
      group: '5 Cánh Trên · Năm Hạnh Tu',
      position: 'Cánh kế bên trái (từ ngoài nhìn vào)',
      title: 'Hạnh Hỷ Xả',
      exemplar: 'Biểu tượng: Đức Phật Di Lặc',
      description:
        'Lòng hoan hỷ, bao dung và dễ tha thứ lỗi lầm cho người khác, giữ nụ cười hiền hòa trong sinh hoạt tập thể.',
      practice:
        'Mỉm cười đón bạn mới, không giữ giận hờn và sẵn sàng nhường nhịn nhau trong trò chơi đội chúng.',
    },
    'thanh-tinh': {
      group: '5 Cánh Trên · Năm Hạnh Tu',
      position: 'Cánh kế bên phải (từ ngoài nhìn vào)',
      title: 'Hạnh Thanh Tịnh',
      exemplar: 'Biểu tượng: Đức Phật A Di Đà',
      description:
        'Giữ thân, khẩu, ý trong sạch từ trang phục áo lam gọn gàng đến lời nói chân thành và tâm niệm thiện lành.',
      practice:
        'Nói lời ái ngữ, giữ vệ sinh sân Chùa Viên Giác và tập ngồi tĩnh tâm 5 phút trước giờ học giáo lý.',
    },
    'tri-tue': {
      group: '5 Cánh Trên · Năm Hạnh Tu',
      position: 'Cánh ngoài cùng bên trái',
      title: 'Hạnh Trí Tuệ',
      exemplar: 'Biểu tượng: Đại Trí Văn Thù Sư Lợi Bồ Tát',
      description:
        'Sự sáng suốt biết phân biệt điều thiện và điều bất thiện, không ngừng học hỏi kiến thức Phật pháp lẫn văn hóa đời sống.',
      practice:
        'Chăm đọc sách, đặt câu hỏi trong giờ thảo luận và biết lắng nghe thấu đáo trước khi nhận xét.',
    },
    'tu-bi': {
      group: '5 Cánh Trên · Năm Hạnh Tu',
      position: 'Cánh ngoài cùng bên phải',
      title: 'Hạnh Từ Bi',
      exemplar: 'Biểu tượng: Đại Từ Đại Bi Quán Thế Âm Bồ Tát',
      description:
        'Tình thương rộng lớn không phân biệt, biết rung cảm trước nỗi khổ của mọi loài và sẵn lòng giúp đỡ bằng hành động thiết thực.',
      practice:
        'Kính thương cha mẹ, bảo vệ cây xanh, loài vật nhỏ và tham gia các chuyến sẻ chia thiện nguyện tại Tam Hiệp.',
    },
    'phat-bao': {
      group: '3 Cánh Dưới · Tam Bảo Nương Tựa',
      position: 'Cánh chính giữa phía dưới',
      title: 'Phật Bảo',
      exemplar: 'Biểu tượng: Bậc Giác Ngộ Toàn Tri (Đức Phật)',
      description:
        'Ba cánh dưới tạo thế nâng đỡ vững chắc cho đóa sen, trong đó cánh tròn chính giữa tượng trưng cho Đức Phật — Đấng Đạo Sư chỉ đường sáng.',
      practice:
        'Kính lễ Đức Phật mỗi sáng tối và noi theo tấm gương từ bi, tỉnh thức của Ngài trong đời sống hằng ngày.',
    },
    'phap-bao': {
      group: '3 Cánh Dưới · Tam Bảo Nương Tựa',
      position: 'Cánh dưới bên trái',
      title: 'Pháp Bảo',
      exemplar: 'Biểu tượng: Giáo pháp chân lý giải thoát',
      description:
        'Lời dạy của Đức Phật là phương thuốc chữa lành phiền não và kim chỉ nam giúp thanh thiếu niên sống an vui, có ích.',
      practice:
        'Chuyên cần học thuộc và áp dụng 5 Điều luật (hoặc 3 Điều luật Oanh Vũ) cùng Tứ Diệu Đế, Bát Chánh Đạo.',
    },
    'tang-bao': {
      group: '3 Cánh Dưới · Tam Bảo Nương Tựa',
      position: 'Cánh dưới bên phải',
      title: 'Tăng Bảo',
      exemplar: 'Biểu tượng: Đoàn thể tu tập thanh tịnh hòa hợp',
      description:
        'Chư Tăng Ni truyền trao chánh pháp và tập thể anh chị em Lam hòa hợp nâng đỡ nhau cùng tiến bước trên đường tu học.',
      practice:
        'Kính trọng quý Thầy Cô tại Chùa Viên Giác và sống hòa thuận, gắn bó cùng anh chị Huynh trưởng, bạn đồng tu.',
    },
    'nen-xanh': {
      group: 'Vòng tròn & Nền sắc',
      position: 'Nền xanh lục và viền trắng viên dung',
      title: 'Viên Dung & Hy Vọng Tuổi Trẻ',
      exemplar: 'Biểu tượng: Sức sống tươi trẻ của thế hệ Áo Lam',
      description:
        'Hình tròn viên mãn biểu trưng cho Đạo Phật viên dung vô ngại. Nền xanh lục tượng trưng cho tuổi trẻ tràn đầy hy vọng và lý tưởng vươn lên.',
      practice:
        'Mang năng lượng tươi trẻ, lạc quan và tinh thần phụng sự lan tỏa niềm vui lành mạnh đến gia đình và cộng đồng.',
    },
  };

  const EVENT_DETAILS = {
    'oanh-vu': {
      badge: 'Tu học Chủ nhật · Ngành Đồng',
      title: 'Lớp Giáo Lý & Thủ Công Oanh Vũ',
      time: 'Mỗi sáng Chủ nhật · 07:45 – 11:00 tại Chùa Viên Giác (417 Phạm Văn Thuận)',
      desc: 'Các em từ 6 đến 12 tuổi được sinh hoạt trong không khí ấm áp như một gia đình: nghe kể chuyện Tiền thân Đức Phật, thực tập hít thở chánh niệm 5 phút, học hát múa vòng tròn và tự tay gấp hoa sen giấy hoặc làm lồng đèn dâng Phật.',
      prep: [
        'Trang phục gọn gàng, lịch sự (áo lam khi đã chính thức vào đoàn)',
        'Bình nước cá nhân và một quyển sổ tay nhỏ cùng bút màu',
        'Phụ huynh đưa đón đúng giờ lúc 07:45 và 11:00 tại cổng Chùa Viên Giác',
      ],
    },
    'trai-he': {
      badge: 'Trại & Kỹ năng · Ngành Thiếu & Thanh',
      title: 'Trại Hè Lục Hòa & Kỹ Năng Ngoài Trời',
      time: 'Tổ chức định kỳ dịp Hè · 2 ngày 1 đêm',
      desc: 'Chương trình rèn luyện kỹ năng thanh niên đặc trưng của GĐPT: dựng lều bạt, cổng trại bằng tre dây, trò chơi lớn giải mật thư theo đề tài Phật sử, thực hành truyền tin Semaphore – Morse, sơ cấp cứu và đêm lửa trại truyền thống.',
      prep: [
        'Áo lam đoàn sinh, mũ tai bèo và giày thể thao bám tốt',
        'Sổ tay chuyên môn, dây dù tập nút dây và còi/đèn pin cá nhân',
        'Phiếu đồng ý tham gia trại có chữ ký của phụ huynh (với em dưới 18 tuổi)',
      ],
    },
    'phung-su': {
      badge: 'Phụng sự & Từ thiện · Toàn Gia đình',
      title: 'Ngày Chủ Nhật Xanh & Sẻ Chia Yêu Thương',
      time: 'Chủ nhật cuối mỗi tháng · Sau giờ sinh hoạt thường kỳ',
      desc: 'Hoạt động thực hành hạnh Từ Bi vào đời sống: các đoàn cùng nhau chăm sóc bồn cây, giữ sạch sân Chùa Viên Giác, phân loại rác tái chế và tự tay gói những phần quà chay hoặc tập vở gửi tặng bà con khó khăn tại Đồng Nai.',
      prep: [
        'Tâm hoan hỷ, tinh thần tự giác không ngại việc chung',
        'Găng tay vải cá nhân (khi tham gia chăm sóc vườn cây)',
        'Có thể đóng góp tùy tâm sách vở cũ còn tốt hoặc đồ dùng học tập',
      ],
    },
  };

  /* --------------------------------------------------------------------------
   * Mobile Navigation & Back to Top
   * -------------------------------------------------------------------------- */
  const navToggle = document.getElementById('nav-toggle');
  const primaryNav = document.getElementById('primary-nav');
  const navLinks = Array.from(document.querySelectorAll('.primary-nav .nav-link'));

  function closeMobileNav() {
    if (!navToggle || !primaryNav) return;
    primaryNav.classList.remove('is-open');
    navToggle.setAttribute('aria-expanded', 'false');
    navToggle.setAttribute('aria-label', 'Mở menu điều hướng');
  }

  if (navToggle && primaryNav) {
    navToggle.addEventListener('click', () => {
      const isOpen = primaryNav.classList.toggle('is-open');
      navToggle.setAttribute('aria-expanded', String(isOpen));
    });
    navLinks.forEach((link) => link.addEventListener('click', closeMobileNav));
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && primaryNav.classList.contains('is-open')) closeMobileNav();
    });
  }

  const backToTop = document.getElementById('back-to-top');
  if (backToTop) {
    window.addEventListener('scroll', () => {
      backToTop.hidden = window.scrollY < 480;
    }, { passive: true });
  }

  /* --------------------------------------------------------------------------
   * Auth Modal & 3-Tier Role Dashboard (Đoàn sinh / Huynh trưởng / Admin)
   * -------------------------------------------------------------------------- */
  const ROLE_LABELS = {
    doan_sinh: 'Đoàn sinh',
    huynh_truong: 'Huynh trưởng',
    admin: 'Admin',
  };

  const headerLoggedOut = document.getElementById('header-auth-logged-out');
  const headerLoggedIn = document.getElementById('header-auth-logged-in');
  const headerUserName = document.getElementById('header-user-name');
  const btnLogout = document.getElementById('btn-logout');

  const authDialog = document.getElementById('auth-dialog');
  const authDialogTitle = document.getElementById('auth-dialog-title');
  const authTabLogin = document.getElementById('auth-tab-login');
  const authTabRegister = document.getElementById('auth-tab-register');
  const authAlert = document.getElementById('auth-alert');
  const loginForm = document.getElementById('login-form');
  const signupForm = document.getElementById('signup-form');

  const roleDashboard = document.getElementById('role-dashboard');
  const roleDashBadge = document.getElementById('role-dash-badge');
  const roleDashSubtitle = document.getElementById('role-dash-subtitle');
  const membersTableBody = document.getElementById('members-table-body');
  const thAdminActions = document.getElementById('th-admin-actions');
  const adminCalBox = document.getElementById('admin-cal-box');
  const adminCalForm = document.getElementById('admin-cal-form');
  const adminCalMsg = document.getElementById('admin-cal-msg');

  function showAuthAlert(msg) {
    if (!authAlert) return;
    authAlert.hidden = !msg;
    authAlert.textContent = msg || '';
  }

  function switchAuthTab(mode) {
    const isReg = mode === 'register';
    showAuthAlert('');
    if (authDialogTitle) authDialogTitle.textContent = isReg ? 'Đăng ký sinh hoạt' : 'Đăng nhập';
    if (authTabLogin) {
      authTabLogin.classList.toggle('is-active', !isReg);
      authTabLogin.setAttribute('aria-selected', String(!isReg));
    }
    if (authTabRegister) {
      authTabRegister.classList.toggle('is-active', isReg);
      authTabRegister.setAttribute('aria-selected', String(isReg));
    }
    if (loginForm) loginForm.hidden = isReg;
    if (signupForm) signupForm.hidden = !isReg;
  }

  function closeDialogEl(dialog) {
    if (!dialog) return;
    if (typeof dialog.close === 'function') dialog.close();
    else dialog.removeAttribute('open');
  }

  document.querySelectorAll('[data-open-auth]').forEach((btn) => {
    btn.addEventListener('click', () => {
      closeMobileNav();
      switchAuthTab(btn.dataset.openAuth || 'login');
      if (authDialog && typeof authDialog.showModal === 'function') authDialog.showModal();
    });
  });

  if (authTabLogin) authTabLogin.addEventListener('click', () => switchAuthTab('login'));
  if (authTabRegister) authTabRegister.addEventListener('click', () => switchAuthTab('register'));

  async function loadRoleDashboard(user) {
    if (!roleDashboard) return;
    if (!user || (user.role !== 'huynh_truong' && user.role !== 'admin')) {
      roleDashboard.hidden = true;
      return;
    }

    try {
      const res = await fetch('/api/members', { credentials: 'same-origin' });
      if (!res.ok) {
        roleDashboard.hidden = true;
        return;
      }
      const data = await res.json();
      const isAdmin = user.role === 'admin';

      roleDashboard.hidden = false;
      if (roleDashBadge) roleDashBadge.textContent = isAdmin ? 'Quản Trị Viên (Admin)' : 'Huynh Trưởng';
      if (roleDashSubtitle) {
        roleDashSubtitle.textContent = isAdmin
          ? 'Bạn có quyền quản trị cao nhất: xem toàn bộ SĐT & thông tin tất cả tài khoản, phân quyền và cập nhật lịch.'
          : 'Danh sách toàn bộ số điện thoại và thông tin các em đoàn sinh GĐPT Giác Viên.';
      }
      if (thAdminActions) thAdminActions.hidden = !isAdmin;
      if (adminCalBox) adminCalBox.hidden = !isAdmin;

      if (membersTableBody) {
        membersTableBody.textContent = '';
        (data.members || []).forEach((m) => {
          const tr = document.createElement('tr');
          const cells = [m.fullName, m.phapDanh || '—', `${m.age}`, m.branch, m.phone, ROLE_LABELS[m.role] || m.role];
          cells.forEach((txt) => {
            const td = document.createElement('td');
            td.textContent = txt;
            tr.appendChild(td);
          });

          if (isAdmin) {
            const tdAct = document.createElement('td');
            const sel = document.createElement('select');
            sel.setAttribute('aria-label', `Đổi quyền cho ${m.fullName}`);
            ['doan_sinh', 'huynh_truong', 'admin'].forEach((rVal) => {
              const opt = document.createElement('option');
              opt.value = rVal;
              opt.textContent = ROLE_LABELS[rVal];
              if (m.role === rVal) opt.selected = true;
              sel.appendChild(opt);
            });
            sel.addEventListener('change', async () => {
              await fetch('/api/admin/role', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({ userId: m.id, role: sel.value }),
              });
              loadRoleDashboard(user);
            });
            tdAct.appendChild(sel);

            if (m.id !== user.id) {
              const delBtn = document.createElement('button');
              delBtn.type = 'button';
              delBtn.className = 'btn btn-secondary btn-sm';
              delBtn.style.marginLeft = '0.4rem';
              delBtn.textContent = 'Xóa';
              delBtn.addEventListener('click', async () => {
                await fetch(`/api/admin/user?id=${m.id}`, {
                  method: 'DELETE',
                  credentials: 'same-origin',
                });
                loadRoleDashboard(user);
              });
              tdAct.appendChild(delBtn);
            }
            tr.appendChild(tdAct);
          }

          membersTableBody.appendChild(tr);
        });
      }
    } catch {
      roleDashboard.hidden = true;
    }
  }

  async function syncAuthState() {
    if (IS_FILE_PROTOCOL) return;
    try {
      const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
      const data = await res.json();
      const user = data.authenticated ? data.user : null;
      if (user) {
        if (headerLoggedOut) headerLoggedOut.hidden = true;
        if (headerLoggedIn) headerLoggedIn.hidden = false;
        if (headerUserName) {
          headerUserName.textContent = `${user.fullName} · ${ROLE_LABELS[user.role] || user.role}`;
        }
      } else {
        if (headerLoggedOut) headerLoggedOut.hidden = false;
        if (headerLoggedIn) headerLoggedIn.hidden = true;
      }
      await loadRoleDashboard(user);
    } catch {
      if (roleDashboard) roleDashboard.hidden = true;
    }
  }

  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      showAuthAlert('');
      const phone = document.getElementById('login-phone').value.trim();
      const password = document.getElementById('login-password').value;
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ phone, password }),
      });
      const data = await res.json();
      if (!res.ok) {
        showAuthAlert(data.error || 'Đăng nhập thất bại.');
        return;
      }
      loginForm.reset();
      closeDialogEl(authDialog);
      await syncAuthState();
    });
  }

  if (signupForm) {
    signupForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      showAuthAlert('');
      const payload = {
        fullName: document.getElementById('signup-name').value.trim(),
        phapDanh: document.getElementById('signup-phapdanh').value.trim(),
        age: Number.parseInt(document.getElementById('signup-age').value, 10),
        branch: document.getElementById('signup-branch').value,
        phone: document.getElementById('signup-phone').value.trim(),
        password: document.getElementById('signup-password').value,
      };
      const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showAuthAlert(data.error || 'Đăng ký thất bại.');
        return;
      }
      signupForm.reset();
      closeDialogEl(authDialog);
      await syncAuthState();
    });
  }

  if (btnLogout) {
    btnLogout.addEventListener('click', async () => {
      await fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' });
      await syncAuthState();
    });
  }

  if (adminCalForm) {
    adminCalForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const eventDate = document.getElementById('admin-cal-date').value;
      const title = document.getElementById('admin-cal-title').value.trim();
      const timeRange = document.getElementById('admin-cal-time').value.trim();
      const res = await fetch('/api/admin/calendar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ eventDate, title, timeRange, summary: title }),
      });
      const data = await res.json();
      if (adminCalMsg) adminCalMsg.textContent = data.message || data.error || '';
      if (res.ok) {
        document.getElementById('admin-cal-title').value = '';
        renderCalendarMonth(calYear, calMonth);
      }
    });
  }

  /* --------------------------------------------------------------------------
   * Các Ngành & Bậc Học (Mở công khai từ SQLite /api/branches)
   * -------------------------------------------------------------------------- */
  const branchesTabsBar = document.getElementById('branches-tabs-bar');
  const branchesPanelsContainer = document.getElementById('branches-panels-container');

  function renderBranchesFromSQL(branches) {
    if (!branchesTabsBar || !branchesPanelsContainer) return;
    branchesTabsBar.textContent = '';
    branchesPanelsContainer.textContent = '';

    const tabButtons = [];
    const tabPanels = [];

    function activateBranchTab(targetTab, focusTab = false) {
      const targetPanelId = targetTab.getAttribute('aria-controls');
      tabButtons.forEach((tab) => {
        const selected = tab === targetTab;
        tab.setAttribute('aria-selected', String(selected));
        tab.tabIndex = selected ? 0 : -1;
        tab.classList.toggle('is-active', selected);
      });
      tabPanels.forEach((panel) => {
        panel.hidden = panel.id !== targetPanelId;
      });
      if (focusTab) targetTab.focus();
    }

    branches.forEach((b, idx) => {
      const isInit = idx === 0;
      const tabId = `tab-${b.slug}`;
      const panelId = `panel-${b.slug}`;

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.setAttribute('role', 'tab');
      btn.id = tabId;
      btn.setAttribute('aria-selected', String(isInit));
      btn.setAttribute('aria-controls', panelId);
      btn.tabIndex = isInit ? 0 : -1;
      btn.className = isInit ? 'tab-btn is-active' : 'tab-btn';

      const spanAge = document.createElement('span');
      spanAge.className = 'tab-age';
      spanAge.textContent = b.tabAge;

      const strongLabel = document.createElement('strong');
      strongLabel.textContent = b.tabLabel;

      btn.appendChild(spanAge);
      btn.appendChild(strongLabel);
      branchesTabsBar.appendChild(btn);
      tabButtons.push(btn);

      const panel = document.createElement('div');
      panel.setAttribute('role', 'tabpanel');
      panel.id = panelId;
      panel.setAttribute('aria-labelledby', tabId);
      panel.className = 'tab-panel card';
      if (!isInit) panel.hidden = true;

      const grid = document.createElement('div');
      grid.className = 'panel-grid';

      const copy = document.createElement('div');
      copy.className = 'panel-copy';

      const badges = document.createElement('div');
      badges.className = 'panel-badges';
      const badge1 = document.createElement('span');
      badge1.className = b.slug === 'dong' ? 'badge badge-stamen' : 'badge badge-leaf';
      badge1.textContent = b.mottoBadge;
      const badge2 = document.createElement('span');
      badge2.className = 'badge badge-lam';
      badge2.textContent = b.teamBadge;
      badges.appendChild(badge1);
      badges.appendChild(badge2);

      const h3 = document.createElement('h3');
      h3.textContent = b.title;
      const desc = document.createElement('p');
      desc.textContent = b.description;
      const h4 = document.createElement('h4');
      h4.textContent = b.trackTitle;

      const ol = document.createElement('ol');
      ol.className = b.steps.length <= 2 ? 'steps-track steps-track-2' : 'steps-track';
      b.steps.forEach((step, sIdx) => {
        const li = document.createElement('li');
        const num = document.createElement('span');
        num.className = 'step-num';
        num.textContent = String(sIdx + 1);
        const textWrap = document.createElement('div');
        const stTitle = document.createElement('strong');
        stTitle.textContent = step.title;
        const stDetail = document.createElement('small');
        stDetail.textContent = step.detail;
        textWrap.appendChild(stTitle);
        textWrap.appendChild(stDetail);
        li.appendChild(num);
        li.appendChild(textWrap);
        ol.appendChild(li);
      });

      copy.appendChild(badges);
      copy.appendChild(h3);
      copy.appendChild(desc);
      copy.appendChild(h4);
      copy.appendChild(ol);

      const fig = document.createElement('figure');
      fig.className = 'panel-art';
      const img = document.createElement('img');
      img.src = b.imagePath;
      img.alt = b.imageAlt;
      img.width = 480;
      img.height = 320;
      fig.appendChild(img);

      grid.appendChild(copy);
      grid.appendChild(fig);
      panel.appendChild(grid);
      branchesPanelsContainer.appendChild(panel);
      tabPanels.push(panel);
    });

    tabButtons.forEach((tab, index) => {
      tab.addEventListener('click', () => activateBranchTab(tab, false));
      tab.addEventListener('keydown', (event) => {
        let nextIndex = null;
        if (event.key === 'ArrowRight') nextIndex = (index + 1) % tabButtons.length;
        else if (event.key === 'ArrowLeft') nextIndex = (index - 1 + tabButtons.length) % tabButtons.length;
        else if (event.key === 'Home') nextIndex = 0;
        else if (event.key === 'End') nextIndex = tabButtons.length - 1;
        if (nextIndex !== null) {
          event.preventDefault();
          activateBranchTab(tabButtons[nextIndex], true);
        }
      });
    });
  }

  async function loadBranches() {
    if (IS_FILE_PROTOCOL) return;
    try {
      const res = await fetch('/api/branches');
      if (!res.ok) return;
      const data = await res.json();
      if (Array.isArray(data.branches)) renderBranchesFromSQL(data.branches);
    } catch {
      // Bỏ qua
    }
  }

  /* --------------------------------------------------------------------------
   * Huy hiệu Hoa Sen & Điều luật
   * -------------------------------------------------------------------------- */
  const hotspotZones = Array.from(document.querySelectorAll('.hotspot-zone[data-part]'));
  const emblemChips = Array.from(document.querySelectorAll('.emblem-chips .chip[data-part]'));
  const emblemGroup = document.getElementById('emblem-group');
  const emblemPosition = document.getElementById('emblem-position');
  const emblemTitle = document.getElementById('emblem-title');
  const emblemExemplar = document.getElementById('emblem-exemplar');
  const emblemDescription = document.getElementById('emblem-description');
  const emblemPractice = document.getElementById('emblem-practice');

  function selectEmblemPart(partKey) {
    const data = EMBLEM_PARTS[partKey];
    if (!data) return;
    hotspotZones.forEach((el) => {
      const match = el.dataset.part === partKey;
      el.classList.toggle('is-active', match);
      el.setAttribute('aria-pressed', String(match));
    });
    emblemChips.forEach((chip) => chip.classList.toggle('is-active', chip.dataset.part === partKey));
    if (emblemGroup) emblemGroup.textContent = data.group;
    if (emblemPosition) emblemPosition.textContent = data.position;
    if (emblemTitle) emblemTitle.textContent = data.title;
    if (emblemExemplar) {
      emblemExemplar.textContent = '';
      const strong = document.createElement('strong');
      strong.textContent = data.exemplar;
      emblemExemplar.appendChild(strong);
    }
    if (emblemDescription) emblemDescription.textContent = data.description;
    if (emblemPractice) emblemPractice.textContent = data.practice;
  }

  hotspotZones.forEach((zone) => {
    zone.addEventListener('click', () => selectEmblemPart(zone.dataset.part));
    zone.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        selectEmblemPart(zone.dataset.part);
      }
    });
  });
  emblemChips.forEach((chip) => chip.addEventListener('click', () => selectEmblemPart(chip.dataset.part)));

  const btnLuatLon = document.getElementById('btn-luat-lon');
  const btnLuatOv = document.getElementById('btn-luat-ov');
  const listLon = document.getElementById('precept-list-lon');
  const listOv = document.getElementById('precept-list-ov');

  function switchPrecepts(mode) {
    const showOv = mode === 'ov';
    if (btnLuatLon) {
      btnLuatLon.classList.toggle('is-active', !showOv);
      btnLuatLon.setAttribute('aria-pressed', String(!showOv));
    }
    if (btnLuatOv) {
      btnLuatOv.classList.toggle('is-active', showOv);
      btnLuatOv.setAttribute('aria-pressed', String(showOv));
    }
    if (listLon) listLon.hidden = showOv;
    if (listOv) listOv.hidden = !showOv;
  }

  if (btnLuatLon && btnLuatOv) {
    btnLuatLon.addEventListener('click', () => switchPrecepts('lon'));
    btnLuatOv.addEventListener('click', () => switchPrecepts('ov'));
  }

  /* --------------------------------------------------------------------------
   * Lịch theo tháng nhỏ gọn ở đầu trang (CN T2 T3 T4 T5 T6 T7 như ảnh 1)
   * -------------------------------------------------------------------------- */
  const calGrid = document.getElementById('calendar-grid');
  const calMonthTitle = document.getElementById('calendar-month-title');
  const calPrevBtn = document.getElementById('cal-prev-month');
  const calNextBtn = document.getElementById('cal-next-month');

  const selectedDayLunar = document.getElementById('selected-day-lunar');
  const selectedEventTitle = document.getElementById('selected-event-title');
  const selectedEventTime = document.getElementById('selected-event-time');
  const selectedEventDesc = document.getElementById('selected-event-desc');

  let calYear = 2026;
  let calMonth = 12;
  let selectedIsoDate = TODAY_ISO;
  let monthEventsMap = new Map();

  function formatIso(y, m, d) {
    return `${String(y).padStart(4, '0')}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
  }

  function updateSelectedDaySheet(isoDate) {
    selectedIsoDate = isoDate;
    const [yStr, mStr, dStr] = isoDate.split('-');
    const y = Number(yStr);
    const m = Number(mStr);
    const d = Number(dStr);
    const isSunday = new Date(y, m - 1, d).getDay() === 0;
    const ev = monthEventsMap.get(isoDate);

    if (ev) {
      if (selectedDayLunar) selectedDayLunar.textContent = ev.lunarLabel || `Ngày ${d}/${m}`;
      if (selectedEventTitle) selectedEventTitle.textContent = ev.title;
      if (selectedEventTime) selectedEventTime.textContent = `${ev.timeRange} · Chùa Viên Giác`;
      if (selectedEventDesc) selectedEventDesc.textContent = ev.summary;
    } else if (isSunday) {
      if (selectedDayLunar) selectedDayLunar.textContent = `Chủ nhật ${d}/${m}`;
      if (selectedEventTitle) selectedEventTitle.textContent = 'Sinh hoạt Chủ nhật GĐPT Giác Viên';
      if (selectedEventTime) selectedEventTime.textContent = '07:45 – 11:00 · Chùa Viên Giác';
      if (selectedEventDesc) {
        selectedEventDesc.textContent =
          'Đón tiếp đoàn sinh Ngành Đồng, Thiếu, Thanh đến học Phật pháp và sinh hoạt tập thể.';
      }
    } else {
      if (selectedDayLunar) selectedDayLunar.textContent = `Ngày ${d}/${m}`;
      if (selectedEventTitle) selectedEventTitle.textContent = 'Chùa Viên Giác mở cửa lễ Phật';
      if (selectedEventTime) selectedEventTime.textContent = '417 Phạm Văn Thuận, Tam Hiệp, Đồng Nai';
      if (selectedEventDesc) {
        selectedEventDesc.textContent = 'Sinh hoạt tập trung GĐPT Giác Viên diễn ra vào sáng Chủ nhật hằng tuần.';
      }
    }

    if (calGrid) {
      calGrid.querySelectorAll('.cal-day[data-date]').forEach((cell) => {
        cell.classList.toggle('is-selected', cell.dataset.date === isoDate);
      });
    }
  }

  async function renderCalendarMonth(year, month) {
    calYear = year;
    calMonth = month;
    if (calMonthTitle) calMonthTitle.textContent = `tháng ${month} ${year}`;

    monthEventsMap = new Map();
    if (!IS_FILE_PROTOCOL) {
      try {
        const res = await fetch(`/api/calendar?year=${year}&month=${month}`);
        if (res.ok) {
          const data = await res.json();
          (data.events || []).forEach((ev) => monthEventsMap.set(ev.eventDate, ev));
        }
      } catch {
        // Bỏ qua
      }
    }

    if (!calGrid) return;
    calGrid.textContent = '';

    const firstDay = new Date(year, month - 1, 1);
    const daysInMonth = new Date(year, month, 0).getDate();
    // Tuần bắt đầu từ Chủ nhật (0) giống ảnh mẫu: CN T2 T3 T4 T5 T6 T7
    const startOffset = firstDay.getDay();

    for (let i = 0; i < startOffset; i += 1) {
      const emptyCell = document.createElement('div');
      emptyCell.className = 'cal-day is-empty';
      emptyCell.setAttribute('aria-hidden', 'true');
      calGrid.appendChild(emptyCell);
    }

    for (let day = 1; day <= daysInMonth; day += 1) {
      const iso = formatIso(year, month, day);
      const isSunday = new Date(year, month - 1, day).getDay() === 0;
      const isToday = iso === TODAY_ISO;
      const ev = monthEventsMap.get(iso);

      const cellBtn = document.createElement('button');
      cellBtn.type = 'button';
      cellBtn.className = 'cal-day';
      cellBtn.dataset.date = iso;
      cellBtn.setAttribute('role', 'gridcell');
      if (isSunday) cellBtn.classList.add('is-sunday');
      if (isToday) cellBtn.classList.add('is-today');
      if (iso === selectedIsoDate) cellBtn.classList.add('is-selected');

      const numSpan = document.createElement('span');
      numSpan.className = 'cal-day-num';
      numSpan.textContent = String(day);
      cellBtn.appendChild(numSpan);

      if (ev) {
        const dot = document.createElement('span');
        dot.className = ev.category === 'nghi-le' ? 'cal-dot cal-dot-lunar' : 'cal-dot cal-dot-sunday';
        cellBtn.appendChild(dot);
      }

      cellBtn.addEventListener('click', () => updateSelectedDaySheet(iso));
      calGrid.appendChild(cellBtn);
    }

    updateSelectedDaySheet(selectedIsoDate);
  }

  if (calPrevBtn) {
    calPrevBtn.addEventListener('click', () => {
      let m = calMonth - 1;
      let y = calYear;
      if (m < 1) {
        m = 12;
        y -= 1;
      }
      if (y >= 2025) renderCalendarMonth(y, m);
    });
  }

  if (calNextBtn) {
    calNextBtn.addEventListener('click', () => {
      let m = calMonth + 1;
      let y = calYear;
      if (m > 12) {
        m = 1;
        y += 1;
      }
      if (y <= 2027) renderCalendarMonth(y, m);
    });
  }

  /* --------------------------------------------------------------------------
   * Lọc hoạt động & Modal chi tiết
   * -------------------------------------------------------------------------- */
  const filterButtons = Array.from(document.querySelectorAll('.filter-bar .chip[data-filter]'));
  const activityCards = Array.from(document.querySelectorAll('.activity-card[data-category]'));

  filterButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const filter = btn.dataset.filter;
      filterButtons.forEach((item) => {
        const active = item === btn;
        item.classList.toggle('is-active', active);
        item.setAttribute('aria-pressed', String(active));
      });
      activityCards.forEach((card) => {
        card.hidden = !(filter === 'all' || card.dataset.category === filter);
      });
    });
  });

  const eventDialog = document.getElementById('event-dialog');
  const eventBadge = document.getElementById('event-dialog-badge');
  const eventTitle = document.getElementById('event-dialog-title');
  const eventTime = document.getElementById('event-dialog-time');
  const eventDesc = document.getElementById('event-dialog-desc');
  const eventPrep = document.getElementById('event-dialog-prep');
  const eventRegisterCta = document.getElementById('event-register-cta');

  document.querySelectorAll('.event-detail-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const info = EVENT_DETAILS[btn.dataset.event];
      if (!info || !eventDialog) return;
      if (eventBadge) eventBadge.textContent = info.badge;
      if (eventTitle) eventTitle.textContent = info.title;
      if (eventTime) eventTime.textContent = info.time;
      if (eventDesc) eventDesc.textContent = info.desc;
      if (eventPrep) {
        eventPrep.textContent = '';
        info.prep.forEach((item) => {
          const li = document.createElement('li');
          li.textContent = item;
          eventPrep.appendChild(li);
        });
      }
      if (typeof eventDialog.showModal === 'function') eventDialog.showModal();
    });
  });

  if (eventRegisterCta && eventDialog) {
    eventRegisterCta.addEventListener('click', () => closeDialogEl(eventDialog));
  }

  document.querySelectorAll('dialog.modal-dialog').forEach((dialog) => {
    dialog.querySelectorAll('[data-close-dialog]').forEach((closeBtn) => {
      closeBtn.addEventListener('click', () => closeDialogEl(dialog));
    });
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) closeDialogEl(dialog);
    });
  });

  /* --------------------------------------------------------------------------
   * Scroll Reveal & Init
   * -------------------------------------------------------------------------- */
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const revealItems = Array.from(document.querySelectorAll('.reveal'));
  if (!prefersReducedMotion && 'IntersectionObserver' in window) {
    document.documentElement.classList.add('js-ready');
    const revealObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.1, rootMargin: '0px 0px -24px 0px' }
    );
    revealItems.forEach((el) => revealObserver.observe(el));
  }

  syncAuthState();
  loadBranches();
  renderCalendarMonth(2026, 12);
})();
