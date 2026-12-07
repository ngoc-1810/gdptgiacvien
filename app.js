/**
 * Gia Đình Phật Tử Giác Viên — Tập lệnh tương tác, Lịch đầu trang & Phân tầng 3 cấp
 */

(() => {
  'use strict';

  const IS_FILE_PROTOCOL = window.location.protocol === 'file:';
  const homePath = window.location.pathname;
  const pages = new Map([
    ['nganh-va-bac-hoc', 'branches'],
    ['bac-hoc', 'study-level'],
    ['hoat-dong-thanh-nien', 'youth'],
    ['noi-dung-thanh-nien', 'youth-activity'],
    ['thong-tin-ca-nhan', 'profile'],
    ['thong-bao-sinh-hoat', 'notices'],
    ['quan-ly-doan-sinh', 'management'],
  ]);
  const pageParams = new URLSearchParams(window.location.search);
  const page = document.body.dataset.page || pages.get(pageParams.get('trang'));
  const privatePage = ['profile', 'notices', 'management'].includes(page);
  if (page) document.body.dataset.page = page;
  if (!page && location.hash === '#cac-nganh') location.replace('?trang=nganh-va-bac-hoc');
  if (!page && location.hash === '#thanh-nien') location.replace('?trang=hoat-dong-thanh-nien');
  const { vietnamDate } = window.gdptMembers;
  const [initialYear, initialMonth] = vietnamDate().split('-').map(Number);

  const EMBLEM_PARTS = {
    'tinh-tan': {
      group: '5 Cánh Trên',
      position: 'Cánh chính giữa cao nhất',
      title: 'Hạnh Tinh Tấn',
      exemplar: 'Biểu tượng: Đức Bổn Sư Thích Ca Mâu Ni',
      description:
        'Cánh giữa vươn cao và nhọn thẳng nhất, nhắc nhở đoàn sinh GĐPT Giác Viên luôn siêng năng tu học, dấn thân bền bỉ trên con đường đạo và bổn phận làm người.',
      practice:
        'Đi sinh hoạt đều đặn mỗi chiều Chủ nhật tại Chùa Viên Giác, kiên trì hoàn thành các bậc học và không nản chí trước thử thách.',
    },
    'hy-xa': {
      group: '5 Cánh Trên',
      position: 'Cánh kế bên trái (từ ngoài nhìn vào)',
      title: 'Hạnh Hỷ Xả',
      exemplar: 'Biểu tượng: Đức Phật Di Lặc',
      description:
        'Lòng hoan hỷ, bao dung và dễ tha thứ lỗi lầm cho người khác, giữ nụ cười hiền hòa trong sinh hoạt tập thể.',
      practice:
        'Mỉm cười đón bạn mới, không giữ giận hờn và sẵn sàng nhường nhịn nhau trong trò chơi đội chúng.',
    },
    'thanh-tinh': {
      group: '5 Cánh Trên',
      position: 'Cánh kế bên phải (từ ngoài nhìn vào)',
      title: 'Hạnh Thanh Tịnh',
      exemplar: 'Biểu tượng: Đức Phật A Di Đà',
      description:
        'Giữ thân, khẩu, ý trong sạch từ trang phục áo lam gọn gàng đến lời nói chân thành và tâm niệm thiện lành.',
      practice:
        'Nói lời ái ngữ, giữ vệ sinh sân Chùa Viên Giác và tập ngồi tĩnh tâm 5 phút trước giờ học giáo lý.',
    },
    'tri-tue': {
      group: '5 Cánh Trên',
      position: 'Cánh ngoài cùng bên trái',
      title: 'Hạnh Trí Tuệ',
      exemplar: 'Biểu tượng: Đại Trí Văn Thù Sư Lợi Bồ Tát',
      description:
        'Sự sáng suốt biết phân biệt điều thiện và điều bất thiện, không ngừng học hỏi kiến thức Phật pháp lẫn văn hóa đời sống.',
      practice:
        'Chăm đọc sách, đặt câu hỏi trong giờ thảo luận và biết lắng nghe thấu đáo trước khi nhận xét.',
    },
    'tu-bi': {
      group: '5 Cánh Trên',
      position: 'Cánh ngoài cùng bên phải',
      title: 'Hạnh Từ Bi',
      exemplar: 'Biểu tượng: Đại Từ Đại Bi Quán Thế Âm Bồ Tát',
      description:
        'Tình thương rộng lớn không phân biệt, biết rung cảm trước nỗi khổ của mọi loài và sẵn lòng giúp đỡ bằng hành động thiết thực.',
      practice:
        'Kính thương cha mẹ, bảo vệ cây xanh, loài vật nhỏ và tham gia các chuyến sẻ chia thiện nguyện tại Tam Hiệp.',
    },
    'phat-bao': {
      group: '3 Cánh Dưới',
      position: 'Cánh chính giữa phía dưới',
      title: 'Phật Bảo',
      exemplar: 'Biểu tượng: Bậc Giác Ngộ Toàn Tri (Đức Phật)',
      description:
        'Ba cánh dưới tạo thế nâng đỡ vững chắc cho đóa sen, trong đó cánh tròn chính giữa tượng trưng cho Đức Phật — Đấng Đạo Sư chỉ đường sáng.',
      practice:
        'Kính lễ Đức Phật mỗi sáng tối và noi theo tấm gương từ bi, tỉnh thức của Ngài trong đời sống hằng ngày.',
    },
    'phap-bao': {
      group: '3 Cánh Dưới',
      position: 'Cánh dưới bên trái',
      title: 'Pháp Bảo',
      exemplar: 'Biểu tượng: Giáo pháp chân lý giải thoát',
      description:
        'Lời dạy của Đức Phật là phương thuốc chữa lành phiền não và kim chỉ nam giúp thanh thiếu niên sống an vui, có ích.',
      practice:
        'Chuyên cần học thuộc và áp dụng 5 Điều luật (hoặc 3 Điều luật Oanh Vũ) cùng Tứ Diệu Đế, Bát Chánh Đạo.',
    },
    'tang-bao': {
      group: '3 Cánh Dưới',
      position: 'Cánh dưới bên phải',
      title: 'Tăng Bảo',
      exemplar: 'Biểu tượng: Đoàn thể tu tập thanh tịnh hòa hợp',
      description:
        'Chư Tăng Ni truyền trao chánh pháp và tập thể anh chị em Lam hòa hợp nâng đỡ nhau cùng tiến bước trên đường tu học.',
      practice:
        'Kính trọng quý Thầy Cô tại Chùa Viên Giác và sống hòa thuận, gắn bó cùng anh chị Huynh trưởng, bạn đồng tu.',
    },
    'nen-xanh': {
      group: 'Hình tròn và màu xanh lá mạ',
      position: 'Nền màu xanh lá mạ và đường tròn trắng viên dung',
      title: 'Hoa sen',
      exemplar: 'Biểu tượng: Sức sống tươi trẻ của thế hệ Áo Lam',
      description:
        'Hình tròn tượng trưng cho sự viên dung hoàn toàn không chướng ngại trong đạo Phật. Màu xanh tượng trưng cho tuổi trẻ tràn đầy hy vọng và niềm tin cho tương lai.',
      practice:
        'Mang năng lượng tươi trẻ, lạc quan và tinh thần phụng sự lan tỏa niềm vui lành mạnh đến gia đình và cộng đồng.',
    },
  };

  const EVENT_DETAILS = {
    'oanh-vu': {
      badge: 'Tu học Chủ nhật · Ngành Đồng',
      title: 'Lớp Giáo Lý & Thủ Công Oanh Vũ',
      time: 'Mỗi chiều Chủ nhật · 13:30 – 16:30 tại Chùa Viên Giác (417 Phạm Văn Thuận)',
      desc: 'Các em từ 6 đến 12 tuổi được sinh hoạt trong không khí ấm áp như một gia đình: nghe kể chuyện Tiền thân Đức Phật, thực tập hít thở chánh niệm 5 phút, học hát múa vòng tròn và tự tay gấp hoa sen giấy hoặc làm lồng đèn dâng Phật.',
      prep: [
        'Trang phục gọn gàng, lịch sự (áo lam khi đã chính thức vào đoàn)',
        'Bình nước cá nhân và một quyển sổ tay nhỏ cùng bút màu',
        'Phụ huynh đưa đón đúng giờ lúc 13:30 và 16:30 tại cổng Chùa Viên Giác',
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
  if (page) {
    for (const link of [document.querySelector('.brand'), ...navLinks]) {
      link.href = homePath + link.getAttribute('href');
      if (pages.get(new URL(link.href).searchParams.get('trang')) === page) link.setAttribute('aria-current', 'page');
    }
    const pageTitles = {
      branches: 'Ngành & Bậc học',
      'study-level': 'Bậc học',
      youth: 'Hoạt động thanh niên',
      'youth-activity': 'Hoạt động thanh niên',
      profile: 'Thông tin cá nhân',
      notices: 'Thông báo sinh hoạt',
      management: 'Danh sách đoàn sinh & Quản trị',
    };
    document.title = pageTitles[page] + ' · GĐPT Giác Viên';
  }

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
      if (e.key === 'Escape' && primaryNav.classList.contains('is-open') && !document.querySelector('#account-menu[open]')) closeMobileNav();
    });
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
  const accountMenu = document.getElementById('account-menu');
  const btnLogout = document.getElementById('btn-logout');
  const profilePage = document.getElementById('profile-page');
  const profileFields = document.getElementById('profile-fields');
  const profileEdit = document.getElementById('profile-edit');
  const profileStatus = document.getElementById('profile-status');
  const profilePhoto = document.getElementById('profile-photo-image');
  const photoPlaceholder = document.getElementById('profile-photo-placeholder');
  const photoInput = document.getElementById('profile-photo-input');
  const photoPicker = document.getElementById('profile-photo-picker');
  const photoStatus = document.getElementById('profile-photo-status');
  const profileTools = document.getElementById('profile-member-tools');
  const memberToolsLink = document.getElementById('member-tools-link');
  const managementLink = document.getElementById('member-management-link');
  const managementStatus = document.getElementById('member-management-status');
  const memberTools = document.getElementById('member-tools');
  const editDialog = document.getElementById('member-edit-dialog');
  const editForm = document.getElementById('member-edit-form');
  const editStatus = document.getElementById('member-edit-status');
  let signedInUser = null;
  let editingMemberId = null;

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

  function roleLabel(user) {
    return user.role === 'doan_sinh' && user.requestedRole === 'huynh_truong'
      ? 'Huynh trưởng (chờ duyệt)'
      : ROLE_LABELS[user.role] || user.role;
  }

  function showSection(section, heading) {
    accountMenu.open = false;
    closeMobileNav();
    section.hidden = false;
    heading.focus({ preventScroll: true });
    section.scrollIntoView();
  }

  function openMemberTools() {
    if (!signedInUser) return;
    const heading = document.getElementById('member-tools-title');
    heading.textContent = 'Điểm danh và báo nghỉ';
    showSection(memberTools, heading);
  }

  function renderPersonalInfo(user) {
    photoPlaceholder.textContent = user.fullName.trim().split(/\s+/).slice(-2)
      .map((word) => Array.from(word)[0]).join('').toLocaleUpperCase('vi');
    if (user.photoRevision) {
      const src = '/api/auth/profile-photo?v=' + encodeURIComponent(user.photoRevision);
      if (profilePhoto.getAttribute('src') !== src) {
        profilePhoto.hidden = false;
        photoPlaceholder.hidden = true;
        profilePhoto.src = src;
      }
    } else {
      profilePhoto.hidden = true;
      photoPlaceholder.hidden = false;
      profilePhoto.removeAttribute('src');
    }
    const [year, month, day] = user.birthDate.split('-');
    const fields = [
      ['Họ và tên', user.fullName], ['Pháp danh', user.phapDanh],
      ['Ngày sinh', day && `${day}/${month}/${year}`], ['Tuổi', user.age],
      ['Ngành', user.branch], ['Số điện thoại', user.phone], ['Email', user.email],
    ];
    const rows = fields.map(([label, value]) => {
      const row = document.createElement('div');
      const title = document.createElement('dt');
      const description = document.createElement('dd');
      title.textContent = label;
      description.textContent = value || '—';
      row.append(title, description);
      return row;
    });
    profileFields.replaceChildren(...rows);
  }

  profilePhoto.addEventListener('error', () => {
    profilePhoto.hidden = true;
    photoPlaceholder.hidden = false;
  });
  photoPicker.addEventListener('click', () => photoInput.click());
  photoInput.addEventListener('change', async () => {
    const file = photoInput.files[0];
    photoInput.value = '';
    if (!signedInUser || !file) return;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 12 * 1024 * 1024) {
      photoStatus.textContent = 'Chọn ảnh JPEG, PNG hoặc WebP không quá 12 MB.';
      return;
    }
    photoPicker.disabled = true;
    photoStatus.textContent = 'Đang cập nhật ảnh…';
    try {
      const bitmap = await createImageBitmap(file);
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 320;
      try {
        const context = canvas.getContext('2d', { alpha: false });
        const side = Math.min(bitmap.width, bitmap.height);
        context.fillStyle = '#ffffff';
        context.fillRect(0, 0, 320, 320);
        context.drawImage(bitmap, (bitmap.width - side) / 2, (bitmap.height - side) / 2, side, side, 0, 0, 320, 320);
      } finally {
        bitmap.close();
      }
      const jpeg = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.86));
      if (!jpeg) throw new Error('Không thể đọc ảnh đã chọn.');
      const response = await fetch('/api/auth/profile-photo', {
        method: 'POST',
        headers: { 'Content-Type': 'image/jpeg' },
        body: jpeg,
        credentials: 'same-origin',
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Chưa lưu được ảnh.');
      await syncAuthState();
      photoStatus.textContent = result.message;
    } catch (error) {
      photoStatus.textContent = error.message || 'Chưa tải được ảnh. Vui lòng thử lại.';
    } finally {
      photoPicker.disabled = false;
    }
  });

  profileTools.addEventListener('click', openMemberTools);
  if (page === 'profile') document.getElementById('profile-open').setAttribute('aria-current', 'page');
  if (page === 'notices') memberToolsLink.setAttribute('aria-current', 'page');
  if (page === 'management') managementLink.setAttribute('aria-current', 'page');
  document.addEventListener('click', (event) => {
    if (!accountMenu.contains(event.target)) accountMenu.open = false;
  });
  accountMenu.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || !accountMenu.open) return;
    accountMenu.open = false;
    headerUserName.focus();
  });

  function updateEditAgeField() {
    const hasBirthDate = Boolean(editForm.elements.birthDate.value);
    editForm.elements.age.disabled = hasBirthDate;
    document.getElementById('member-edit-age-field').hidden = hasBirthDate;
  }

  function openMemberEditor(member) {
    const actor = signedInUser;
    if (!actor) return;
    const ownProfile = actor.id === member.id;
    if (!ownProfile && actor.role !== 'admin'
        && !(actor.role === 'huynh_truong' && member.role === 'doan_sinh')) return;
    editingMemberId = member.id;
    document.getElementById('member-edit-title').textContent = ownProfile
      ? 'Chỉnh sửa thông tin cá nhân' : `Chỉnh sửa thông tin ${ROLE_LABELS[member.role]}`;
    for (const field of ['fullName', 'phapDanh', 'birthDate', 'phone', 'age', 'role']) {
      editForm.elements[field].value = member[field] ?? '';
    }
    const roleField = editForm.elements.role;
    const adminOption = roleField.querySelector('option[value="admin"]');
    adminOption.hidden = adminOption.disabled = actor.role !== 'admin';
    roleField.disabled = ownProfile;
    document.getElementById('member-edit-role-field').hidden = roleField.disabled;
    editForm.elements.birthDate.max = vietnamDate();
    updateEditAgeField();
    editStatus.textContent = '';
    editDialog.showModal();
  }

  profileEdit.addEventListener('click', () => {
    if (signedInUser) openMemberEditor(signedInUser);
  });
  document.getElementById('tracking-profile').addEventListener('gdpt:edit-member', (event) => openMemberEditor(event.detail));
  editForm.elements.birthDate.addEventListener('input', updateEditAgeField);
  editForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!signedInUser || editingMemberId === null) return;
    const submit = editForm.querySelector('button[type="submit"]');
    const resultStatus = page === 'profile' ? profileStatus
      : page === 'management' ? managementStatus : document.getElementById('member-message');
    const actorId = signedInUser.id;
    submit.disabled = true;
    editStatus.textContent = 'Đang lưu…';
    resultStatus.textContent = '';
    try {
      const fields = Object.fromEntries(new FormData(editForm));
      const response = await fetch('/api/member-profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ ...fields, userId: editingMemberId }),
      });
      const data = await response.json();
      if (!response.ok) {
        editStatus.textContent = data.error || 'Chưa lưu được thay đổi.';
        return;
      }
      closeDialogEl(editDialog);
      if (page === 'profile') await syncAuthState();
      if (page === 'management') await loadRoleDashboard(signedInUser);
      if (page === 'notices') await window.gdptMembers.refreshTracking();
      if (signedInUser?.id === actorId) resultStatus.textContent = data.message;
    } catch {
      editStatus.textContent = 'Không kết nối được máy chủ. Vui lòng thử lại.';
    } finally {
      submit.disabled = false;
    }
  });
  editDialog.addEventListener('close', () => { editingMemberId = null; });

  async function loadRoleDashboard(user) {
    if (!roleDashboard) return;
    if (page !== 'management' || user?.role !== 'admin') {
      roleDashboard.hidden = true;
      return;
    }

    try {
      const res = await fetch('/api/members', { credentials: 'same-origin' });
      if (signedInUser?.id !== user.id || signedInUser?.role !== user.role) return;
      if (!res.ok) {
        roleDashboard.hidden = true;
        return;
      }
      const data = await res.json();
      if (signedInUser?.id !== user.id || signedInUser?.role !== user.role) return;
      roleDashboard.hidden = false;
      if (roleDashBadge) roleDashBadge.textContent = 'Quản Trị Viên (Admin)';
      if (roleDashSubtitle) {
        roleDashSubtitle.textContent = 'Chỉnh sửa thông tin Đoàn sinh và Huynh trưởng, phân quyền tài khoản.';
      }
      if (thAdminActions) thAdminActions.hidden = false;

      if (membersTableBody) {
        membersTableBody.textContent = '';
        (data.members || []).forEach((m) => {
          const tr = document.createElement('tr');
          const cells = [m.fullName, m.phapDanh || '—', `${m.age}`, m.branch, m.phone, roleLabel(m)];
          cells.forEach((txt) => {
            const td = document.createElement('td');
            td.textContent = txt;
            tr.appendChild(td);
          });

          {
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
            if (m.role === 'doan_sinh' || m.role === 'huynh_truong') {
              const editButton = document.createElement('button');
              editButton.type = 'button';
              editButton.className = 'btn btn-secondary btn-sm member-edit-button';
              editButton.textContent = 'Chỉnh sửa';
              editButton.setAttribute('aria-label', `Chỉnh sửa thông tin của ${m.fullName}`);
              editButton.addEventListener('click', () => openMemberEditor(m));
              tdAct.appendChild(editButton);
            } else {
              tdAct.appendChild(sel);
            }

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
      if (signedInUser?.id === user.id && signedInUser?.role === user.role) roleDashboard.hidden = true;
    }
  }

  let lastUserKey;
  async function syncAuthState() {
    if (IS_FILE_PROTOCOL) return;
    try {
      const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
      const data = await res.json();
      const user = data.authenticated ? data.user : null;
      const isStaff = ['huynh_truong', 'admin'].includes(user?.role);
      if (privatePage && (!user || (page === 'notices' && !isStaff) || (page === 'management' && user.role !== 'admin'))) {
        window.location.replace(homePath);
        return;
      }
      const identityChanged = signedInUser?.id !== user?.id;
      const roleChanged = signedInUser?.role !== user?.role;
      signedInUser = user;
      memberToolsLink.hidden = !isStaff;
      managementLink.hidden = user?.role !== 'admin';
      profileTools.hidden = !['doan_sinh', 'huynh_truong'].includes(user?.role);
      profileEdit.hidden = !user;
      if (identityChanged || !user) {
        accountMenu.open = false;
        profileFields.replaceChildren();
        profileStatus.textContent = '';
        photoStatus.textContent = '';
        managementStatus.textContent = '';
      }
      if (identityChanged || roleChanged || !user) closeDialogEl(editDialog);
      if (user) {
        if (headerLoggedOut) headerLoggedOut.hidden = true;
        if (headerLoggedIn) headerLoggedIn.hidden = false;
        if (headerUserName) {
          headerUserName.textContent = `${user.fullName} · ${roleLabel(user)}`;
        }
      } else {
        if (headerLoggedOut) headerLoggedOut.hidden = false;
        if (headerLoggedIn) headerLoggedIn.hidden = true;
      }
      window.gdptMembers.update(user);
      if (page === 'notices') memberTools.hidden = false;
      const key = JSON.stringify(user);
      if (key !== lastUserKey) {
        lastUserKey = key;
        if (page === 'profile') {
          renderPersonalInfo(user);
          profilePage.hidden = false;
        }
        await loadRoleDashboard(user);
      }
    } catch {
      // Retain the current view during a temporary connection loss.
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

  let googleToken = '';
  function updateGoogleSignup() {
    const google = Boolean(googleToken);
    document.getElementById('signup-phone').required = !google;
    document.getElementById('signup-phone-label').textContent = google ? 'Số điện thoại (nếu có)' : 'Số điện thoại *';
    document.getElementById('signup-google').hidden = google;
    document.getElementById('signup-email-field').hidden = google;
  }
  const googleFragment = location.hash.slice(1);
  if (googleFragment.startsWith('google-profile=')) {
    googleToken = googleFragment.split('=')[1];
    history.replaceState(null, '', location.pathname + location.search);
    updateGoogleSignup();
    switchAuthTab('register');
    authDialog?.showModal();
  } else if (['google-unavailable', 'google-error'].includes(googleFragment)) {
    history.replaceState(null, '', location.pathname + location.search);
    switchAuthTab('login');
    authDialog?.showModal();
    showAuthAlert(googleFragment === 'google-unavailable'
      ? 'Máy chủ chưa cấu hình đăng nhập Gmail.' : 'Không thể xác minh Gmail. Vui lòng thử lại.');
  }

  if (signupForm) {
    signupForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!signupForm.reportValidity()) return;
      showAuthAlert('');
      const payload = {
        fullName: document.getElementById('signup-name').value.trim(),
        phapDanh: document.getElementById('signup-phapdanh').value.trim(),
        birthDate: document.getElementById('signup-birth').value,
        email: document.getElementById('signup-email').value.trim(),
        requestedRole: new FormData(signupForm).get('requestedRole'),
        googleToken,
        phone: document.getElementById('signup-phone').value.trim(),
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
      googleToken = '';
      updateGoogleSignup();
      closeDialogEl(authDialog);
      await syncAuthState();
    });
  }

  if (btnLogout) {
    btnLogout.addEventListener('click', async () => {
      accountMenu.open = false;
      await fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' });
      await syncAuthState();
    });
  }

  if (adminCalForm) {
    const dateField = document.getElementById('admin-cal-date');
    const titleField = document.getElementById('admin-cal-title');
    const locationField = document.getElementById('admin-cal-location');
    const notesField = document.getElementById('admin-cal-notes');
    dateField.value = vietnamDate();
    adminCalForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const eventDate = dateField.value;
      const title = titleField.value.trim();
      const timeRange = document.getElementById('admin-cal-time').value.trim();
      const location = locationField.value.trim();
      const summary = notesField.value.trim();
      const submit = adminCalForm.querySelector('button[type="submit"]');
      submit.disabled = true;
      adminCalMsg.textContent = '';
      try {
        const res = await fetch('/api/admin/calendar', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'same-origin',
          body: JSON.stringify({ eventDate, title, timeRange, location, summary }),
        });
        const data = await res.json();
        adminCalMsg.textContent = data.message || data.error || '';
        if (res.ok) {
          titleField.value = '';
          notesField.value = '';
        }
      } catch {
        adminCalMsg.textContent = 'Không kết nối được máy chủ. Vui lòng thử lại.';
      } finally {
        submit.disabled = false;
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

    const activeIndex = Math.max(0, branches.findIndex((branch) => branch.slug === pageParams.get('nganh')));
    branches.forEach((b, idx) => {
      const isInit = idx === activeIndex;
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
        const link = document.createElement('a');
        link.href = '?' + new URLSearchParams({ trang: 'bac-hoc', nganh: b.slug, bac: String(sIdx + 1) });
        link.className = 'step-link';
        const num = document.createElement('span');
        num.className = 'step-num';
        num.setAttribute('aria-hidden', 'true');
        num.textContent = String(sIdx + 1);
        const stTitle = document.createElement('strong');
        stTitle.textContent = step.title;
        link.append(num, stTitle);
        li.appendChild(link);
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
    const message = document.getElementById('resource-message');
    try {
      const res = await fetch('/api/branches');
      if (!res.ok) throw new Error('Không tải được danh sách các ngành.');
      const data = await res.json();
      if (page === 'branches') {
        renderBranchesFromSQL(data.branches);
        return;
      }
      const branch = data.branches.find((item) => item.slug === pageParams.get('nganh'));
      const level = branch?.steps.find((_, index) => String(index + 1) === pageParams.get('bac'));
      if (!level) {
        message.textContent = 'Không tìm thấy bậc học này.';
        return;
      }
      document.getElementById('resource-back').href = '?' + new URLSearchParams({
        trang: 'nganh-va-bac-hoc', nganh: branch.slug,
      });
      renderResource(level.title, 'Tài liệu sẽ được bổ sung.');
    } catch {
      if (page === 'study-level') message.textContent = 'Chưa tải được bậc học. Vui lòng thử lại.';
    }
  }

  function renderResource(title, message) {
    document.getElementById('resource-title').textContent = title;
    document.getElementById('resource-message').textContent = message;
    document.title = title + ' · GĐPT Giác Viên';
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

  const dayDetails = document.getElementById('compact-day-detail');
  const eventTemplate = document.getElementById('calendar-event-template');

  let calYear = initialYear;
  let calMonth = initialMonth;
  let selectedIsoDate = vietnamDate();
  let calendarRequest = 0;
  let renderedCalendar = "";
  let monthEventsMap = new Map();

  function formatIso(y, m, d) {
    return `${String(y).padStart(4, '0')}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
  }

  // Ngày Sóc theo thuật toán Hồ Ngọc Đức, tính theo UTC+7.
  // https://thuviengdpt.info/thuat-toan-tinh-am-lich/
  function vietnamNewMoonDay(k) {
    const t = k / 1236.85;
    const t2 = t ** 2;
    const t3 = t ** 3;
    const sin = (degrees) => Math.sin(degrees * Math.PI / 180);
    const mean = 2415020.75933 + 29.53058868 * k + 0.0001178 * t2 - 0.000000155 * t3
      + 0.00033 * sin(166.56 + 132.87 * t - 0.009173 * t2);
    const sun = 359.2242 + 29.10535608 * k - 0.0000333 * t2 - 0.00000347 * t3;
    const moon = 306.0253 + 385.81691806 * k + 0.0107306 * t2 + 0.00001236 * t3;
    const latitude = 21.2964 + 390.67050646 * k - 0.0016528 * t2 - 0.00000239 * t3;
    const correction = (0.1734 - 0.000393 * t) * sin(sun) + 0.0021 * sin(2 * sun)
      - 0.4068 * sin(moon) + 0.0161 * sin(2 * moon) - 0.0004 * sin(3 * moon)
      + 0.0104 * sin(2 * latitude) - 0.0051 * sin(sun + moon) - 0.0074 * sin(sun - moon)
      + 0.0004 * sin(2 * latitude + sun) - 0.0004 * sin(2 * latitude - sun)
      - 0.0006 * sin(2 * latitude + moon) + 0.0010 * sin(2 * latitude - moon)
      + 0.0005 * sin(2 * moon + sun);
    const deltaTime = -0.000278 + 0.000265 * t + 0.000262 * t2;
    return Math.floor(mean + correction - deltaTime + 0.5 + 7 / 24);
  }

  function julianDay(civilDate) {
    return civilDate.getTime() / 86400000 + 2440588;
  }

  function vietnamSolarTerm(day) {
    const t = (day - 2451545.5 - 7 / 24) / 36525;
    const t2 = t ** 2;
    const anomaly = (357.52910 + 35999.05030 * t - 0.0001559 * t2 - 0.00000048 * t ** 3) * Math.PI / 180;
    const longitude = 280.46645 + 36000.76983 * t + 0.0003032 * t2
      + (1.914600 - 0.004817 * t - 0.000014 * t2) * Math.sin(anomaly)
      + (0.019993 - 0.000101 * t) * Math.sin(2 * anomaly) + 0.000290 * Math.sin(3 * anomaly);
    return Math.floor(((longitude % 360 + 360) % 360) / 30);
  }

  // Tháng 11 âm lịch chứa Đông chí. Hai tháng 11 liên tiếp xác định năm có tháng nhuận.
  function lunarMonthElevenCycle(year) {
    const yearEnd = julianDay(new Date(Date.UTC(year, 11, 31)));
    const cycle = Math.floor((yearEnd - 2415021) / 29.530588853);
    return vietnamSolarTerm(vietnamNewMoonDay(cycle)) >= 9 ? cycle - 1 : cycle;
  }

  function vietnamLunarDate(civilDate) {
    const day = julianDay(civilDate);
    let cycle = Math.floor((day - 2415021.076998695) / 29.530588853);
    if (vietnamNewMoonDay(cycle + 1) <= day) cycle += 1;
    const year = civilDate.getUTCFullYear();
    const monthEleven = lunarMonthElevenCycle(year);
    const anchorYear = cycle < monthEleven ? year - 1 : year;
    const anchor = cycle < monthEleven ? lunarMonthElevenCycle(anchorYear) : monthEleven;
    const nextAnchor = lunarMonthElevenCycle(anchorYear + 1);
    let monthOffset = cycle - anchor;
    let leap = false;
    if (nextAnchor - anchor === 13) {
      for (let candidate = anchor + 1; candidate <= cycle; candidate += 1) {
        if (vietnamSolarTerm(vietnamNewMoonDay(candidate)) === vietnamSolarTerm(vietnamNewMoonDay(candidate + 1))) {
          monthOffset -= 1;
          leap = candidate === cycle;
          break;
        }
      }
    }
    return { day: day - vietnamNewMoonDay(cycle) + 1, month: (10 + monthOffset) % 12 + 1, leap };
  }

  function addCalendarEvent(events, date, event) {
    if (!events.has(date)) events.set(date, []);
    events.get(date).push(event);
  }

  function updateSelectedDaySheet(isoDate) {
    selectedIsoDate = isoDate;
    const events = monthEventsMap.get(isoDate) || [];
    const [, month, day] = isoDate.split('-').map(Number);
    dayDetails.hidden = events.length === 0;
    dayDetails.replaceChildren(...events.map((event) => {
      const item = eventTemplate.content.cloneNode(true);
      item.querySelector('strong').textContent = event.title;
      item.querySelector('.badge').textContent = event.lunarLabel || 'Ngày ' + day + '/' + month;
      const time = item.querySelector('.compact-detail-time');
      const location = event.location ?? (event.timeRange ? 'Chùa Viên Giác' : '');
      const timeAndPlace = [event.timeRange, location].filter(Boolean).join(' · ');
      time.hidden = !timeAndPlace;
      time.textContent = timeAndPlace;
      const description = item.querySelector('.compact-detail-desc');
      description.hidden = !event.summary;
      description.textContent = event.summary || '';
      return item;
    }));

    if (calGrid) {
      calGrid.querySelectorAll('.cal-day[data-date]').forEach((cell) => {
        cell.classList.toggle('is-selected', cell.dataset.date === isoDate);
      });
    }
  }

  async function renderCalendarMonth(year, month) {
    calYear = year;
    calMonth = month;

    const request = ++calendarRequest;
    const nextEvents = new Map();
    if (!IS_FILE_PROTOCOL) {
      try {
        const res = await fetch(`/api/calendar?year=${year}&month=${month}`);
        if (!res.ok && renderedCalendar) return;
        if (res.ok) {
          const data = await res.json();
          (data.events || []).forEach((ev) => addCalendarEvent(nextEvents, ev.eventDate, ev));
        }
      } catch {
        if (renderedCalendar) return;
      }
    }

    if (!calGrid || request !== calendarRequest) return;
    const today = vietnamDate();
    const daysInMonth = new Date(Date.UTC(year, month, 0)).getUTCDate();
    for (let day = 1; day <= daysInMonth; day += 1) {
      const date = new Date(Date.UTC(year, month - 1, day));
      const iso = formatIso(year, month, day);
      if (date.getUTCDay() === 0 && !nextEvents.get(iso)?.some((event) => event.category !== 'nghi-le')) {
        addCalendarEvent(nextEvents, iso, {
          title: 'Sinh hoạt Chủ nhật GĐPT Giác Viên',
          timeRange: '13:30 – 16:30',
          location: 'Chùa Viên Giác',
          summary: 'Đón tiếp đoàn sinh Ngành Đồng, Thiếu, Thanh đến học Phật pháp và sinh hoạt tập thể.',
        });
      }
      const lunar = vietnamLunarDate(date);
      if (lunar.day === 14 || lunar.day === 30) {
        const monthLabel = `${lunar.month}${lunar.leap ? ' nhuận' : ''}`;
        addCalendarEvent(nextEvents, iso, {
          title: `Ngày ${lunar.day} tháng ${monthLabel} âm lịch – Lễ Sám hối`,
          lunarLabel: `${lunar.day}/${monthLabel} ÂL`,
          timeRange: '18:30 – 20:00',
          location: 'Chùa Viên Giác',
          summary: 'Cùng quý Phật tử hành trì thời kinh tối, hồi hướng bình an đến gia đình và chúng sanh.',
        });
      }
    }
    const signature = JSON.stringify([year, month, today, [...nextEvents]]);
    if (renderedCalendar === signature) return;
    renderedCalendar = signature;
    if (calMonthTitle) calMonthTitle.textContent = `tháng ${month} ${year}`;
    monthEventsMap = nextEvents;
    if (!selectedIsoDate.startsWith(formatIso(year, month, 1).slice(0, 7))) {
      selectedIsoDate = (year === Number(today.slice(0, 4)) && month === Number(today.slice(5, 7))) ? today : formatIso(year, month, 1);
    }
    calGrid.textContent = '';

    const startOffset = new Date(Date.UTC(year, month - 1, 1)).getUTCDay();

    for (let i = 0; i < startOffset; i += 1) {
      const emptyCell = document.createElement('div');
      emptyCell.className = 'cal-day is-empty';
      emptyCell.setAttribute('aria-hidden', 'true');
      calGrid.appendChild(emptyCell);
    }

    for (let day = 1; day <= daysInMonth; day += 1) {
      const iso = formatIso(year, month, day);
      const isSunday = (startOffset + day - 1) % 7 === 0;
      const isToday = iso === today;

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

      if (monthEventsMap.has(iso)) {
        const dot = document.createElement('span');
        dot.className = 'cal-dot cal-dot-event';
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
      if (y >= 2024) renderCalendarMonth(y, m);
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
      if (y <= 2030) renderCalendarMonth(y, m);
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
  if (page === 'branches' || page === 'study-level') {
    document.getElementById(page === 'branches' ? 'cac-nganh' : 'resource-page').hidden = false;
    loadBranches();
  }
  if (page === 'youth') document.getElementById('thanh-nien').hidden = false;
  if (page === 'youth-activity') {
    const back = document.getElementById('resource-back');
    back.href = '?trang=hoat-dong-thanh-nien';
    back.textContent = '← Hoạt động thanh niên';
    const activity = Array.from(document.querySelectorAll('.youth-activities a')).find((link) =>
      new URL(link.href).searchParams.get('hoat-dong') === pageParams.get('hoat-dong'));
    renderResource(activity?.textContent || 'Hoạt động thanh niên',
      activity ? 'Tài liệu sẽ được bổ sung.' : 'Không tìm thấy hoạt động này.');
    document.getElementById('resource-page').hidden = false;
  }
  if (!page) renderCalendarMonth(initialYear, initialMonth);
  if (!IS_FILE_PROTOCOL) {
    const liveCalendar = !page && 'EventSource' in window ? new EventSource('/api/calendar/updates') : null;
    liveCalendar?.addEventListener('calendar', () => renderCalendarMonth(calYear, calMonth));
    let calendarFallback = 0;
    setInterval(() => {
      if (!document.hidden) {
        calendarFallback += 1;
        if (!page && (!liveCalendar || calendarFallback % 6 === 0)) renderCalendarMonth(calYear, calMonth);
        syncAuthState();
      }
    }, 5000);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) {
        if (!page) renderCalendarMonth(calYear, calMonth);
        syncAuthState();
      }
    });
  }
})();
