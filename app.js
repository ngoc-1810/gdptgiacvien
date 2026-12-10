/**
 * lệnh tương tác, Lịch đầu trang & Phân tầng 3 cấp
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
    ['tong-quan', 'overview'],
    ['thong-bao-sinh-hoat', 'notices'],
    ['hop-thu-thong-bao', 'inbox'],
    ['theo-doi-doan-sinh', 'tracking'],
    ['on-tap', 'review'],
    ['them-thong-bao-su-kien', 'staff-announcements'],
    ['lien-he', 'contact'],
    ['quan-ly-doan-sinh', 'management'],
    ['cai-dat', 'settings'],
    ['xac-thuc-gmail', 'email-auth'],
    ['tao-cau-hoi', 'review-create'],
  ]);
  const pageParams = new URLSearchParams(window.location.search);
  const page = document.body.dataset.page || pages.get(pageParams.get('trang'));
  const privatePage = ['profile', 'overview', 'notices', 'inbox', 'tracking', 'management', 'staff-announcements', 'review', 'settings'].includes(page);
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
      title: 'Lớp học Giáo Lý',
      time: 'Mỗi chiều Chủ nhật · 13:30 – 16:30 tại Chùa Viên Giác (417 Phạm Văn Thuận)',
      desc: 'Học về lịch sử Đức Phật Thích Ca, Quy Y Tam Bảo, Tứ Trọng Ân, Thập Thiện Nghiệp, Lục Hoà, mục đích và châm ngôn của GĐPT, ý nghĩa huy hiệu hoa sen.',
      prep: [
        'Trang phục áo học sinh, quần xanh đen hoặc tây đen (áo lam và nón tứ ân khi đã chính thức vào đoàn).',
        'Sách vở và bút để học tập.',
        'Phụ huynh đưa đón đúng giờ lúc 13:30 và 16:30 tại cổng Chùa Viên Giác.',
      ],
    },
    'trai-he': {
      badge: 'Trại & Kỹ năng · Ngành Thiếu & Thanh',
      title: 'Trại Hè và Kỹ Năng Ngoài Trời',
      time: 'Tổ chức định kỳ dịp Hè · 2 ngày 1 đêm',
      desc: 'Chương trình rèn luyện kỹ năng thanh niên đặc trưng của GĐPT: dựng lều bạt, cổng trại bằng tre dây, trò chơi lớn giải mật thư theo đề tài Phật sử, thực hành truyền tin Semaphore – Morse, sơ cấp cứu và đêm lửa trại truyền thống.',
      prep: [
        'Áo lam, nón tứ ân, giày bata xanh cho nam và giày trắng cho nữ, vớ lam.',
        'Vở chuyên môn, dây dù 2m, gậy 2m, áo mưa, thuốc (nếu có bệnh), bình nước, C sủi, chén bát và muỗng đũa.',
        'Phiếu đồng ý tham gia trại có chữ ký gồm họ tên đầy đủ của phụ huynh và số điện thoại.',
      ],
    },
    'phung-su': {
      badge: 'Phụng sự · Toàn Gia đình',
      title: 'Chia Sẽ Yêu Thương',
      time: 'Chủ nhật cuối mỗi tháng · Sau giờ sinh hoạt thường kỳ',
      desc: 'Cùng nhau dọn vệ sinh khuôn viên Chùa Viên Giác.',
      prep: [
        'Tâm hoan hỷ, tinh thần tự giác không ngại việc chung.',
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
      overview: 'Tổng quan',
      notices: 'Điểm danh sinh hoạt',
      tracking: 'Theo dõi đoàn sinh',
      'staff-announcements': 'Quản lý',
      contact: 'Liên hệ',
      'email-auth': 'Xác thực Gmail',
      'review-create': 'Tạo câu hỏi',
      management: 'Danh sách đoàn sinh & Quản trị',
      settings: 'Cài đặt',
      inbox: 'Hộp thư thông báo',
      review: 'Ôn tập',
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
  const memberToolsLink = document.getElementById('member-tools-link');
  const trackingNavLink = document.getElementById('tracking-nav-link');
  const staffToolsLink = document.getElementById('staff-tools-link');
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
      ? 'Huynh trưởng (đang chờ duyệt)'
      : ROLE_LABELS[user.role] || user.role;
  }

  // "Trần Xuân Ngọc" -> "Xuân Ngọc"; "Ngọc" -> "Ngọc"
  function shortName(fullName) {
    return String(fullName || '').trim().split(/\s+/).slice(-2).join(' ');
  }

  // Ngành (theo tuổi) tách biệt với Vai trò (quyền trong hệ thống)
  // Người đăng ký Huynh trưởng: ngành luôn là "Huynh trưởng"; trang cá nhân ghi thêm "(chờ duyệt)" nếu chưa được cấp quyền.
  function branchLabel(user, { showPending = false } = {}) {
    if (user?.role === 'huynh_truong') return 'Huynh trưởng';
    if (user?.role === 'doan_sinh' && user?.requestedRole === 'huynh_truong') {
      return showPending ? 'Huynh trưởng (chờ duyệt)' : 'Huynh trưởng';
    }
    const branch = String(user?.branch || '').trim();
    if (!branch || /^huynh\s*trưởng$/i.test(branch)) return 'Không thuộc ngành';
    return branch;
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
      ['Giới tính', user.gender === 'nam' ? 'Nam' : user.gender === 'nu' ? 'Nữ' : ''],
      ['Ngành', branchLabel(user, { showPending: true })], ['Vai trò', roleLabel(user)],
      ['Số điện thoại', user.phone], ['Email', user.email],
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
  // Khung chỉnh ảnh đại diện: kéo để di chuyển, thanh trượt / lăn chuột / chụm 2 ngón để phóng to
  async function openPhotoCropper(file) {
    let bitmap;
    try {
      bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
    } catch {
      throw new Error('Không thể đọc ảnh đã chọn.');
    }
    return new Promise((resolve) => {
      const OUT = 480;
      const dialog = document.createElement('dialog');
      dialog.className = 'modal-dialog cropper-dialog';
      dialog.setAttribute('aria-label', 'Chỉnh ảnh đại diện');
      const surface = el('div', 'dialog-surface cropper-surface');
      const heading = el('h2', 'cropper-title', 'Chỉnh ảnh đại diện');
      const hint = el('p', 'cropper-hint', 'Kéo ảnh lên, xuống, sang trái, sang phải để di chuyển; dùng thanh trượt để phóng to hoặc thu nhỏ cho khuôn mặt nằm gọn trong vòng tròn.');
      const stage = el('div', 'cropper-stage');
      const canvas = el('canvas', 'cropper-canvas');
      canvas.setAttribute('aria-label', 'Khung xem trước ảnh đại diện');
      stage.appendChild(canvas);
      const zoomLabel = el('label', 'cropper-zoom');
      zoomLabel.append(el('span', '', '－'));
      const zoom = el('input');
      zoom.type = 'range';
      zoom.min = '0.5';
      zoom.max = '4';
      zoom.step = '0.01';
      zoom.value = '1';
      zoom.setAttribute('aria-label', 'Phóng to hoặc thu nhỏ');
      zoomLabel.append(zoom, el('span', '', '＋'));
      const actions = el('div', 'cropper-actions');
      const cancel = el('button', 'btn btn-secondary', 'Hủy');
      cancel.type = 'button';
      const confirm = el('button', 'btn btn-primary', 'Xác nhận');
      confirm.type = 'button';
      actions.append(cancel, confirm);
      surface.append(heading, hint, stage, zoomLabel, actions);
      dialog.appendChild(surface);
      document.body.appendChild(dialog);

      const W = bitmap.width;
      const H = bitmap.height;
      let size = 280;
      let factor = 1;
      let offX = 0;
      let offY = 0;
      const base = () => size / Math.min(W, H);
      const clamp = () => {
        const s = base() * factor;
        // Cho kéo tự do ngang/dọc; chỉ giữ để ảnh không trôi hẳn ra khỏi khung
        const maxX = (W * s + size) / 2 - 20;
        const maxY = (H * s + size) / 2 - 20;
        offX = Math.min(maxX, Math.max(-maxX, offX));
        offY = Math.min(maxY, Math.max(-maxY, offY));
      };
      const drawTo = (ctx, px, ratio) => {
        const s = base() * factor * ratio;
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, px, px);
        ctx.drawImage(bitmap, px / 2 - (W * s) / 2 + offX * ratio, px / 2 - (H * s) / 2 + offY * ratio, W * s, H * s);
      };
      const render = () => {
        clamp();
        const dpr = window.devicePixelRatio || 1;
        canvas.width = canvas.height = Math.round(size * dpr);
        drawTo(canvas.getContext('2d'), canvas.width, dpr);
      };
      const setFactor = (next, cx = 0, cy = 0) => {
        const prev = factor;
        factor = Math.min(4, Math.max(0.5, next));
        // Giữ điểm đang chụm/lăn chuột đứng yên khi phóng to
        offX = cx - ((cx - offX) * factor) / prev;
        offY = cy - ((cy - offY) * factor) / prev;
        zoom.value = String(factor);
        render();
      };
      const resize = () => {
        size = Math.round(Math.min(300, stage.clientWidth || 280));
        canvas.style.width = canvas.style.height = `${size}px`;
        render();
      };

      const pointers = new Map();
      let pinchStart = null;
      canvas.addEventListener('pointerdown', (e) => {
        canvas.setPointerCapture(e.pointerId);
        pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (pointers.size === 2) {
          const [a, b] = [...pointers.values()];
          pinchStart = { dist: Math.hypot(a.x - b.x, a.y - b.y), factor };
        }
      });
      canvas.addEventListener('pointermove', (e) => {
        const prev = pointers.get(e.pointerId);
        if (!prev) return;
        pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (pointers.size === 2 && pinchStart) {
          const [a, b] = [...pointers.values()];
          setFactor(pinchStart.factor * (Math.hypot(a.x - b.x, a.y - b.y) / pinchStart.dist));
        } else if (pointers.size === 1) {
          offX += e.clientX - prev.x;
          offY += e.clientY - prev.y;
          render();
        }
      });
      const release = (e) => {
        pointers.delete(e.pointerId);
        if (pointers.size < 2) pinchStart = null;
      };
      canvas.addEventListener('pointerup', release);
      canvas.addEventListener('pointercancel', release);
      canvas.addEventListener('wheel', (e) => {
        e.preventDefault();
        const rect = canvas.getBoundingClientRect();
        setFactor(factor * (e.deltaY < 0 ? 1.08 : 1 / 1.08),
          e.clientX - rect.left - size / 2, e.clientY - rect.top - size / 2);
      }, { passive: false });
      zoom.addEventListener('input', () => setFactor(Number(zoom.value)));
      canvas.tabIndex = 0;
      canvas.addEventListener('keydown', (e) => {
        const step = { ArrowLeft: [10, 0], ArrowRight: [-10, 0], ArrowUp: [0, 10], ArrowDown: [0, -10] }[e.key];
        if (!step) return;
        e.preventDefault();
        offX += step[0];
        offY += step[1];
        render();
      });

      const finish = (blob) => {
        window.removeEventListener('resize', resize);
        bitmap.close();
        dialog.close();
        dialog.remove();
        resolve(blob);
      };
      cancel.addEventListener('click', () => finish(null));
      dialog.addEventListener('cancel', (e) => { e.preventDefault(); finish(null); });
      confirm.addEventListener('click', () => {
        const out = document.createElement('canvas');
        out.width = out.height = OUT;
        drawTo(out.getContext('2d', { alpha: false }), OUT, OUT / size);
        confirm.disabled = true;
        out.toBlob((blob) => finish(blob), 'image/jpeg', 0.88);
      });
      window.addEventListener('resize', resize);
      dialog.showModal();
      resize();
    });
  }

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
    try {
      photoStatus.textContent = 'Kéo ảnh và phóng to/thu nhỏ cho vừa khung, rồi bấm Xác nhận.';
      const jpeg = await openPhotoCropper(file);
      if (!jpeg) {
        photoStatus.textContent = 'Đã hủy đổi ảnh đại diện.';
        return;
      }
      photoStatus.textContent = 'Đang cập nhật ảnh…';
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

  // Trang "Xác thực Gmail": đăng nhập bằng mã / quên mật khẩu
  const emailAuthPage = document.getElementById('email-auth-page');
  if (emailAuthPage && page === 'email-auth') {
    emailAuthPage.hidden = false;
    const codeForm = document.getElementById('email-code-form');
    const verifyForm = document.getElementById('email-verify-form');
    const emailInput = document.getElementById('email-auth-email');
    const codeInput = document.getElementById('email-auth-code');
    const passwordField = document.getElementById('email-auth-password-field');
    const passwordInput = document.getElementById('email-auth-password');
    const statusEl = document.getElementById('email-auth-status');
    const introEl = document.getElementById('email-auth-intro');
    const verifyBtn = document.getElementById('email-verify-submit');
    const sendBtn = document.getElementById('email-code-send');
    const modeButtons = [...emailAuthPage.querySelectorAll('[data-email-mode]')];
    let mode = pageParams.get('che-do') === 'dang-nhap' ? 'dang-nhap' : 'quen-mat-khau';
    const setStatus = (text, isError = false) => {
      statusEl.textContent = text;
      statusEl.classList.toggle('is-error', isError);
    };
    const showStep = (step) => {
      codeForm.hidden = step !== 'email';
      verifyForm.hidden = step !== 'code';
      if (step === 'code') codeInput.focus();
    };
    const applyMode = () => {
      const reset = mode === 'quen-mat-khau';
      modeButtons.forEach((btn) => {
        const active = btn.dataset.emailMode === mode;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-selected', String(active));
      });
      introEl.textContent = reset
        ? 'Nhập Gmail bạn đã dùng khi đăng ký. Trang sẽ gửi một mã gồm 6 số vào Gmail đó để bạn đặt mật khẩu mới.'
        : 'Nhập Gmail bạn đã dùng khi đăng ký. Trang sẽ gửi một mã gồm 6 số vào Gmail đó để bạn đăng nhập mà không cần mật khẩu.';
      passwordField.hidden = !reset;
      passwordInput.required = reset;
      verifyBtn.textContent = reset ? 'Đặt mật khẩu mới' : 'Đăng nhập';
      const url = new URL(window.location.href);
      url.searchParams.set('che-do', mode);
      history.replaceState(null, '', url);
    };
    modeButtons.forEach((btn) => btn.addEventListener('click', () => {
      mode = btn.dataset.emailMode;
      applyMode();
      showStep('email');
      setStatus('');
    }));
    const requestCode = async () => {
      const email = emailInput.value.trim();
      if (!emailInput.checkValidity() || !email) {
        setStatus('Vui lòng nhập đúng địa chỉ Gmail.', true);
        emailInput.focus();
        return;
      }
      sendBtn.disabled = true;
      setStatus('Đang gửi mã...');
      try {
        const res = await fetch('/api/auth/email-code', {
          method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, purpose: mode === 'quen-mat-khau' ? 'reset' : 'login' }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          setStatus(data.error || 'Chưa gửi được mã. Vui lòng thử lại.', true);
          return;
        }
        setStatus('Đã gửi mã xác thực. Vui lòng kiểm tra Gmail ở mục Hộp thư đến hoặc mục Thư rác (Spam).');
        showStep('code');
      } catch {
        setStatus('Mất kết nối. Vui lòng thử lại.', true);
      } finally {
        sendBtn.disabled = false;
      }
    };
    codeForm.addEventListener('submit', (e) => { e.preventDefault(); requestCode(); });
    document.getElementById('email-auth-resend').addEventListener('click', requestCode);
    document.getElementById('email-auth-change').addEventListener('click', () => {
      showStep('email');
      setStatus('');
      emailInput.focus();
    });
    codeInput.addEventListener('input', () => { codeInput.value = codeInput.value.replace(/\D/g, '').slice(0, 6); });
    verifyForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const reset = mode === 'quen-mat-khau';
      if (codeInput.value.length !== 6) {
        setStatus('Mã xác thực gồm 6 số.', true);
        codeInput.focus();
        return;
      }
      if (reset && passwordInput.value.length < 6) {
        setStatus('Mật khẩu mới cần ít nhất 6 ký tự.', true);
        passwordInput.focus();
        return;
      }
      verifyBtn.disabled = true;
      try {
        const res = await fetch(reset ? '/api/auth/email-reset' : '/api/auth/email-login', {
          method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: emailInput.value.trim(), code: codeInput.value, password: passwordInput.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          setStatus(data.error || 'Chưa xác thực được. Vui lòng thử lại.', true);
          return;
        }
        setStatus(`${data.message} Đang chuyển về trang chủ...`);
        window.setTimeout(() => window.location.assign(homePath), 1200);
      } catch {
        setStatus('Mất kết nối. Vui lòng thử lại.', true);
      } finally {
        verifyBtn.disabled = false;
      }
    });
    fetch('/api/auth/me', { credentials: 'same-origin' }).then((r) => r.json()).then((d) => {
      if (d.user?.email && !emailInput.value) emailInput.value = d.user.email;
    }).catch(() => {});
    applyMode();
    // Chưa có Gmail gửi mã: báo chưa hỗ trợ và hướng dẫn liên hệ SĐT
    const showUnavailable = () => {
      document.getElementById('email-auth-unavailable').hidden = false;
      [codeForm, verifyForm, introEl, emailAuthPage.querySelector('.email-auth-switch')].forEach((node) => { node.hidden = true; });
      setStatus('');
    };
    showUnavailable();
    fetch('/api/auth/email-status', { credentials: 'same-origin' }).then((r) => r.json()).then((d) => {
      if (!d.enabled) return;
      document.getElementById('email-auth-unavailable').hidden = true;
      introEl.hidden = false;
      // Mỗi lối vào chỉ hiện đúng một chức năng: không hiện nút chuyển giữa "Đăng nhập bằng mã" và "Quên mật khẩu"
      emailAuthPage.querySelector('.email-auth-switch').hidden = true;
      showStep('email');
    }).catch(() => {});
  }

  if (page === 'profile') document.getElementById('profile-open').setAttribute('aria-current', 'page');
  if (page === 'notices') memberToolsLink.setAttribute('aria-current', 'page');
  if (page === 'overview') document.getElementById('overview-nav-link')?.setAttribute('aria-current', 'page');
  if (page === 'inbox') document.getElementById('notice-open')?.setAttribute('aria-current', 'page');
  if (page === 'tracking' && trackingNavLink) trackingNavLink.setAttribute('aria-current', 'page');
  if (page === 'staff-announcements' && staffToolsLink) staffToolsLink.setAttribute('aria-current', 'page');
  if (page === 'management') managementLink.setAttribute('aria-current', 'page');
  if (page === 'settings') document.getElementById('settings-nav-link')?.setAttribute('aria-current', 'page');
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
    for (const field of ['fullName', 'phapDanh', 'birthDate', 'phone', 'age', 'gender', 'email', 'role']) {
      editForm.elements[field].value = member[field] ?? '';
    }
    const emailField = editForm.elements.email;
    emailField.disabled = false;
    document.getElementById('member-edit-email-field').hidden = false;
    const roleField = editForm.elements.role;
    const adminOption = roleField.querySelector('option[value="admin"]');
    adminOption.hidden = adminOption.disabled = actor.role !== 'admin';
    roleField.disabled = ownProfile;
    document.getElementById('member-edit-role-field').hidden = roleField.disabled;
    const pwSection = document.getElementById('member-edit-password-field');
    if (pwSection) {
      const isAdmin = actor.role === 'admin';
      pwSection.hidden = !isAdmin;
      const newPw = document.getElementById('member-edit-new-password');
      if (newPw) newPw.value = '';
    }
    editForm.noValidate = actor.role === 'admin';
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

  // Admin tạo tài khoản cho người khác (không ràng buộc)
  const acuDialog = document.getElementById('admin-create-user-dialog');
  const acuForm = document.getElementById('admin-create-user-form');
  document.getElementById('admin-create-user-btn')?.addEventListener('click', () => {
    acuForm.reset();
    document.getElementById('acu-status').textContent = '';
    acuDialog.showModal();
  });
  acuForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('acu-status');
    const body = Object.fromEntries(new FormData(acuForm));
    status.textContent = 'Đang tạo…';
    try {
      const res = await fetch('/api/admin/create-user', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin',
        body: JSON.stringify(body),
      });
      const data = await res.json();
      status.textContent = data.message || data.error || '';
      if (res.ok) {
        acuDialog.close();
        if (managementStatus) managementStatus.textContent = data.message;
        loadRoleDashboard(signedInUser);
      }
    } catch {
      status.textContent = 'Không kết nối được máy chủ. Vui lòng thử lại.';
    }
  });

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
        roleDashSubtitle.textContent = '';
      }
      if (thAdminActions) thAdminActions.hidden = false;

      if (membersTableBody) {
        membersTableBody.textContent = '';
        (data.members || []).forEach((m) => {
          const tr = document.createElement('tr');
          const cells = [m.fullName, m.phapDanh || '—', `${m.age}`, branchLabel(m), m.phone, roleLabel(m)];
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
              const lockBtn = document.createElement('button');
              lockBtn.type = 'button';
              lockBtn.className = 'btn btn-secondary btn-sm';
              lockBtn.style.marginLeft = '0.4rem';
              lockBtn.textContent = m.isLocked ? 'Mở khóa' : 'Khóa';
              lockBtn.addEventListener('click', async () => {
                await fetch('/api/admin/lock', {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  credentials: 'same-origin',
                  body: JSON.stringify({ userId: m.id, locked: !m.isLocked }),
                });
                loadRoleDashboard(user);
              });
              tdAct.appendChild(lockBtn);

              const delBtn = document.createElement('button');
              delBtn.type = 'button';
              delBtn.className = 'btn btn-secondary btn-sm';
              delBtn.style.marginLeft = '0.4rem';
              delBtn.textContent = 'Xóa';
              delBtn.addEventListener('click', async () => {
                if (!window.confirm(`Cảnh báo: Bạn có chắc chắn muốn xóa vĩnh viễn tài khoản "${m.fullName}" không?\nNhấn OK để xác nhận xóa, hoặc Cancel để hủy bỏ.`)) return;
                await fetch(`/api/admin/user?id=${m.id}`, {
                  method: 'DELETE',
                  credentials: 'same-origin',
                });
                loadRoleDashboard(user);
              });
              tdAct.appendChild(delBtn);

              // Admin vào thẳng tài khoản này để xem mọi thứ (tin nhắn, thông tin...)
              const goBtn = document.createElement('button');
              goBtn.type = 'button';
              goBtn.className = 'btn btn-primary btn-sm';
              goBtn.style.marginLeft = '0.4rem';
              goBtn.textContent = 'Truy cập';
              goBtn.setAttribute('aria-label', `Truy cập tài khoản của ${m.fullName}`);
              goBtn.addEventListener('click', async () => {
                if (!window.confirm(`Truy cập vào tài khoản "${m.fullName}"?\nBạn sẽ xem trang web như người này. Bấm "Quay lại Admin" ở đầu trang để trở về.`)) return;
                const res = await fetch('/api/admin/impersonate', {
                  method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin',
                  body: JSON.stringify({ userId: m.id }),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) { window.alert(data.error || 'Không truy cập được.'); return; }
                window.location.href = homePath;
              });
              tdAct.appendChild(goBtn);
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
  function updateLetterBadges(unreadCount, user) {
    const isStaff = ['huynh_truong', 'admin'].includes(user?.role);
    [['my-messages-unread', user?.role === 'doan_sinh'], ['contact-unread', isStaff]].forEach(([id, mine]) => {
      const badge = document.getElementById(id);
      if (!badge) return;
      const show = mine && unreadCount > 0;
      badge.textContent = show ? String(unreadCount) : '';
      badge.hidden = !show;
    });
  }

  async function refreshLetterUnread(user) {
    if (!user) return;
    try {
      const box = user.role === 'huynh_truong' ? '?box=doan_sinh' : '';
      const [lettersRes, dmRes] = await Promise.all([
        fetch(`/api/letters${box}`, { credentials: 'same-origin' }),
        fetch('/api/dm/threads', { credentials: 'same-origin' }),
      ]);
      const letters = lettersRes.ok ? await lettersRes.json() : {};
      const dms = dmRes.ok ? await dmRes.json() : {};
      updateLetterBadges((letters.unreadCount || 0) + (dms.unreadCount || 0), user);
    } catch {
      // Ignore background badge check errors
    }
  }

  function bindEnterSubmit(textarea, form) {
    if (!textarea || !form) return;
    textarea.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        form.requestSubmit();
      }
    });
  }

  // Tệp đính kèm tin nhắn: ảnh / video (nút 🖼) và file bất kỳ (nút 📎), gửi nguyên bản, tối đa 20 MB
  const MAX_ATTACH_BYTES = 20 * 1024 * 1024;

  function formatSize(bytes) {
    if (bytes >= 1048576) return `${(bytes / 1048576).toFixed(1).replace('.', ',')} MB`;
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }

  function uploadAttachment(file, onProgress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', '/api/attachments');
      xhr.withCredentials = true;
      xhr.setRequestHeader('Content-Type', file.type || 'application/octet-stream');
      xhr.setRequestHeader('X-File-Name', encodeURIComponent(file.name || 'tep-dinh-kem'));
      xhr.upload.onprogress = (e) => { if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100)); };
      xhr.onload = () => {
        let data = {};
        try { data = JSON.parse(xhr.responseText); } catch { /* bỏ qua */ }
        if (xhr.status === 200 && data.attachment) resolve(data.attachment);
        else reject(new Error(data.error || 'Không tải được tệp lên.'));
      };
      xhr.onerror = () => reject(new Error('Mất kết nối khi tải tệp lên. Vui lòng thử lại.'));
      xhr.send(file);
    });
  }

  function createAttachPicker() {
    const makeInput = (accept) => {
      const input = document.createElement('input');
      input.type = 'file';
      if (accept) input.accept = accept;
      input.hidden = true;
      return input;
    };
    const makeButton = (icon, label) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'chat-icon-btn chat-attach-btn';
      btn.textContent = icon;
      btn.title = label;
      btn.setAttribute('aria-label', label);
      return btn;
    };
    const mediaInput = makeInput('image/*,video/*');
    const fileInput = makeInput('');
    const mediaButton = makeButton('🖼', 'Gửi ảnh hoặc video (dưới 20 MB)');
    const fileButton = makeButton('📎', 'Gửi file (dưới 20 MB)');
    const preview = document.createElement('div');
    preview.className = 'chat-attach-preview';
    preview.hidden = true;
    let chosen = null;
    let thumbUrl = '';
    const clear = () => {
      chosen = null;
      mediaInput.value = '';
      fileInput.value = '';
      if (thumbUrl) URL.revokeObjectURL(thumbUrl);
      thumbUrl = '';
      preview.replaceChildren();
      preview.hidden = true;
    };
    const choose = (file, mediaOnly) => {
      if (!file) return;
      if (mediaOnly && !/^(image|video)\//.test(file.type)) {
        window.alert('Nút này chỉ gửi ảnh hoặc video. Để gửi file khác, hãy bấm nút 📎.');
        clear();
        return;
      }
      if (file.size > MAX_ATTACH_BYTES) {
        window.alert('Tệp lớn hơn 20 MB, vui lòng chọn tệp khác.');
        clear();
        return;
      }
      clear();
      chosen = file;
      const isImage = file.type.startsWith('image/');
      const isVideo = file.type.startsWith('video/');
      if (isImage) {
        thumbUrl = URL.createObjectURL(file);
        const img = document.createElement('img');
        img.src = thumbUrl;
        img.alt = 'Ảnh sẽ gửi';
        preview.appendChild(img);
      }
      const label = document.createElement('span');
      label.className = 'chat-attach-name';
      label.textContent = `${isImage ? '🖼' : isVideo ? '🎬' : '📄'} ${file.name} · ${formatSize(file.size)}`;
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'chat-link-btn is-danger';
      remove.textContent = 'Bỏ';
      remove.addEventListener('click', clear);
      preview.append(label, remove);
      preview.hidden = false;
    };
    mediaButton.addEventListener('click', () => mediaInput.click());
    fileButton.addEventListener('click', () => fileInput.click());
    mediaInput.addEventListener('change', () => choose(mediaInput.files && mediaInput.files[0], true));
    fileInput.addEventListener('change', () => choose(fileInput.files && fileInput.files[0], false));
    return {
      buttons: [mediaButton, fileButton],
      inputs: [mediaInput, fileInput],
      preview,
      clear,
      get hasFile() { return Boolean(chosen); },
      async upload(onProgress) { return chosen ? (await uploadAttachment(chosen, onProgress)).id : null; },
    };
  }

  function appendMessageImage(parent, item) {
    if (!item) return;
    if (item.image === '1') {
      parent.appendChild(el('p', 'msg-image-note', '🖼 Có ảnh đính kèm'));
    } else if (item.image) {
      const img = document.createElement('img');
      img.className = 'msg-image';
      img.src = item.image;
      img.alt = 'Ảnh đính kèm tin nhắn';
      img.loading = 'lazy';
      parent.appendChild(img);
    }
    const att = item.attachment;
    if (!att) return;
    if (att.kind === 'image') {
      const link = document.createElement('a');
      link.href = att.url;
      link.target = '_blank';
      link.rel = 'noopener';
      const img = document.createElement('img');
      img.className = 'msg-image';
      img.src = att.url;
      img.alt = att.name;
      img.loading = 'lazy';
      link.appendChild(img);
      parent.appendChild(link);
    } else if (att.kind === 'video') {
      const video = document.createElement('video');
      video.className = 'msg-video';
      video.src = att.url;
      video.controls = true;
      video.preload = 'metadata';
      video.playsInline = true;
      parent.appendChild(video);
    } else {
      const link = document.createElement('a');
      link.className = 'chat-file';
      link.href = att.url;
      link.download = att.name;
      link.append(el('span', 'chat-file-icon', '📄'), el('span', 'chat-file-name', att.name), el('span', 'chat-file-size', formatSize(att.size)));
      parent.appendChild(link);
    }
  }

  // ------------------------------------------------------------------
  // Tin nhắn kiểu Messenger: dùng chung cho Đoàn sinh / Huynh trưởng / Admin
  // ------------------------------------------------------------------
  function smallButton(label, extraClass = '') {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `chat-link-btn ${extraClass}`.trim();
    btn.textContent = label;
    return btn;
  }

  async function letterRequest(url, options, confirmText) {
    if (confirmText && !window.confirm(confirmText)) return false;
    const res = await fetch(url, { credentials: 'same-origin', ...options });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      window.alert(data.error || 'Không thể thực hiện yêu cầu.');
      return false;
    }
    return true;
  }

  const recallRequest = (payload) => letterRequest('/api/letters/recall', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  }, 'Thu hồi tin nhắn này? Người nhận sẽ chỉ thấy "Tin nhắn đã được thu hồi".');

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function chatInitials(name) {
    return String(name || '?').trim().split(/\s+/).slice(-2)
      .map((w) => Array.from(w)[0] || '').join('').toLocaleUpperCase('vi') || '?';
  }

  function chatAvatar(name, tone = '', userId = null, photo = null) {
    const avatar = el('span', `chat-avatar ${tone}`.trim(), chatInitials(name));
    if (userId && photo) {
      const img = el('img');
      img.alt = '';
      img.loading = 'lazy';
      img.src = `/api/auth/profile-photo?user=${userId}&v=${encodeURIComponent(photo)}`;
      img.addEventListener('error', () => img.remove());
      avatar.appendChild(img);
    }
    return avatar;
  }

  function parseChatTime(text) {
    const m = String(text || '').match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/);
    return m ? new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]) : null;
  }

  function chatTimeLabel(text) {
    const d = parseChatTime(text);
    if (!d) return '';
    const now = new Date();
    const days = Math.floor((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 86400000);
    if (days <= 0) return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
    if (days < 7) return d.getDay() === 0 ? 'CN' : `Thứ ${d.getDay() + 1}`;
    return `${d.getDate()}/${d.getMonth() + 1}`;
  }

  const chatApps = new Set();

  function mountChatApp(mount, { closable = false } = {}) {
    if (!mount) return null;
    const state = { tab: 'chats', view: null, search: '', closable, mount };
    mount.replaceChildren();
    const app = el('div', 'chat-app');
    mount.appendChild(app);
    state.app = app;
    chatApps.add(state);
    renderChatHome(state);
    return state;
  }

  function renderChatHome(state) {
    state.view = null;
    const { app } = state;
    app.replaceChildren();
    const head = el('header', 'chat-head');
    if (state.closable) {
      const close = el('button', 'chat-icon-btn', '‹');
      close.type = 'button';
      close.setAttribute('aria-label', 'Đóng tin nhắn');
      close.addEventListener('click', () => closeDialogEl(state.mount.closest('dialog')));
      head.appendChild(close);
    }
    head.appendChild(el('h2', 'chat-brand', 'Gia Đình Phật Tử Giác Viên'));
    const newGroup = el('button', 'chat-new-group', '＋ Tạo nhóm');
    newGroup.type = 'button';
    newGroup.setAttribute('aria-label', 'Tạo nhóm chat');
    newGroup.addEventListener('click', () => renderCreateGroup(state));
    head.appendChild(newGroup);
    const searchWrap = el('label', 'chat-search');
    searchWrap.appendChild(el('span', 'chat-search-icon', '⌕'));
    const search = el('input');
    search.type = 'search';
    search.placeholder = 'Tìm kiếm';
    search.value = state.search;
    search.setAttribute('aria-label', 'Tìm kiếm tin nhắn hoặc người');
    searchWrap.appendChild(search);
    const body = el('div', 'chat-list');
    const nav = el('nav', 'chat-tabs');
    nav.setAttribute('aria-label', 'Mục tin nhắn');
    const tabChats = el('button', 'chat-tab');
    tabChats.type = 'button';
    tabChats.append(el('span', 'chat-tab-icon', '💬'), el('span', '', 'Đoạn chat'));
    const chatBadge = el('span', 'chat-tab-badge');
    chatBadge.hidden = true;
    tabChats.appendChild(chatBadge);
    const tabPeople = el('button', 'chat-tab');
    tabPeople.type = 'button';
    tabPeople.append(el('span', 'chat-tab-icon', '👥'), el('span', '', 'Mọi người'));
    const tabs = { chats: tabChats, people: tabPeople };
    if (signedInUser?.role === 'doan_sinh') {
      const tabContact = el('button', 'chat-tab');
      tabContact.type = 'button';
      tabContact.append(el('span', 'chat-tab-icon', '✉️'), el('span', '', 'Liên hệ'));
      tabs.contact = tabContact;
    } else if (state.tab === 'contact') {
      state.tab = 'chats';
    }
    nav.append(...Object.values(tabs));
    app.append(head, searchWrap, body, nav);
    state.listEl = body;
    state.badgeEl = chatBadge;
    const setTab = (tab) => {
      state.tab = tab;
      Object.entries(tabs).forEach(([key, btn]) => {
        btn.classList.toggle('is-active', key === tab);
        btn.setAttribute('aria-current', key === tab ? 'page' : 'false');
      });
      searchWrap.hidden = tab === 'contact';
      if (tab === 'contact') renderContactForm(state);
      else loadChatList(state);
    };
    state.setTab = setTab;
    Object.entries(tabs).forEach(([key, btn]) => btn.addEventListener('click', () => setTab(key)));
    search.addEventListener('input', () => {
      state.search = search.value;
      filterChatRows(state);
    });
    setTab(state.tab);
  }

  // Tab "Liên hệ" của Đoàn sinh: gửi thư mới tới Ban Huynh Trưởng
  function renderContactForm(state) {
    const list = state.listEl;
    const form = el('form', 'chat-contact-form');
    form.appendChild(el('h3', 'chat-contact-title', 'Liên hệ Ban Huynh Trưởng'));
    const modeBox = el('fieldset', 'chat-visibility');
    modeBox.appendChild(el('legend', '', 'Gửi thư dưới dạng'));
    const modeHint = el('p', 'chat-visibility-hint', 'Chọn một trong hai cách gửi.');
    [['an_danh', '🙈 Ẩn danh', 'Huynh trưởng chỉ thấy "Đoàn sinh"'],
      ['cong_khai', '🙋 Công khai', 'Huynh trưởng thấy tên của bạn']].forEach(([value, label, note]) => {
      const option = el('label', 'chat-visibility-option');
      const radio = el('input');
      radio.type = 'radio';
      radio.name = 'visibility';
      radio.value = value;
      radio.required = true;
      radio.addEventListener('change', () => { modeHint.textContent = note; });
      option.append(radio, el('span', '', label));
      modeBox.appendChild(option);
    });
    modeBox.appendChild(modeHint);
    form.appendChild(modeBox);
    const titleLabel = el('label', 'chat-field', 'Tiêu đề');
    const title = el('input');
    title.required = true;
    title.minLength = 2;
    title.maxLength = 150;
    title.placeholder = 'Nhập tiêu đề...';
    titleLabel.appendChild(title);
    const bodyLabel = el('label', 'chat-field', 'Nội dung');
    const body = el('textarea');
    body.required = true;
    body.minLength = 2;
    body.maxLength = 2000;
    body.rows = 5;
    body.placeholder = 'Nhập nội dung gửi Ban Huynh Trưởng...';
    bodyLabel.appendChild(body);
    const picker = createAttachPicker();
    state.picker = picker;
    const attachRow = el('div', 'chat-contact-attach');
    attachRow.append(...picker.buttons, el('span', 'chat-contact-hint', 'Ảnh, video hoặc file dưới 20 MB'), ...picker.inputs);
    const status = el('p', 'chat-contact-status');
    status.setAttribute('role', 'status');
    const send = el('button', 'chat-send chat-contact-send', 'Gửi thư');
    send.type = 'submit';
    form.append(titleLabel, bodyLabel, attachRow, picker.preview, status, send);
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      send.disabled = true;
      state.busy = true;
      status.textContent = 'Đang gửi thư...';
      try {
        const attachmentId = await picker.upload((pct) => { status.textContent = `Đang tải tệp lên... ${pct}%`; });
        const res = await fetch('/api/send-letter', {
          method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title: title.value.trim(), body: body.value.trim(), attachmentId,
            visibility: form.elements.visibility.value,
          }),
        });
        const data = await res.json().catch(() => ({}));
        status.textContent = data.message || data.error || '';
        if (res.ok) {
          picker.clear();
          state.busy = false;
          state.setTab('chats');
          return;
        }
      } catch (error) {
        status.textContent = error.message || 'Không thể gửi thư. Vui lòng thử lại.';
      }
      state.busy = false;
      send.disabled = false;
    });
    list.replaceChildren(form);
  }

  function filterChatRows(state) {
    const q = state.search.trim().toLocaleLowerCase('vi');
    state.listEl.querySelectorAll('.chat-row').forEach((row) => {
      row.hidden = Boolean(q) && !row.dataset.search.includes(q);
    });
  }

  function chatRow({ name, sub, time, unread, tone, onClick, userId, photo }) {
    const row = el('button', `chat-row${unread ? ' is-unread' : ''}`);
    row.type = 'button';
    row.dataset.search = `${name} ${sub || ''}`.toLocaleLowerCase('vi');
    const text = el('span', 'chat-row-text');
    text.append(el('span', 'chat-row-name', name), el('span', 'chat-row-sub', sub || ''));
    const side = el('span', 'chat-row-side');
    if (time) side.appendChild(el('span', 'chat-row-time', time));
    if (unread) side.appendChild(el('span', 'chat-dot'));
    row.append(chatAvatar(name, tone, userId, photo), text, side);
    row.addEventListener('click', onClick);
    return row;
  }

  function lettersBoxFor(user) {
    return user?.role === 'huynh_truong' ? 'doan_sinh' : '';
  }

  async function fetchChatData() {
    const user = signedInUser;
    const box = lettersBoxFor(user);
    const [lettersRes, dmRes, groupRes] = await Promise.all([
      fetch(`/api/letters${box ? `?box=${box}` : ''}`, { credentials: 'same-origin' }),
      fetch('/api/dm/threads', { credentials: 'same-origin' }),
      fetch('/api/group/list', { credentials: 'same-origin' }),
    ]);
    const letters = lettersRes.ok ? await lettersRes.json() : { letters: [] };
    const dms = dmRes.ok ? await dmRes.json() : { threads: [] };
    const groups = groupRes.ok ? await groupRes.json() : { groups: [] };
    return { letters, dms, groups };
  }

  async function loadChatList(state) {
    const list = state.listEl;
    const user = signedInUser;
    if (!user) {
      list.replaceChildren(el('p', 'chat-empty', 'Vui lòng đăng nhập để xem tin nhắn.'));
      return;
    }
    list.replaceChildren(el('p', 'chat-empty', 'Đang tải...'));
    try {
      if (state.tab === 'people') {
        const res = await fetch('/api/dm/people', { credentials: 'same-origin' });
        const data = await res.json();
        if (state.tab !== 'people' || state.view) return;
        list.replaceChildren();
        if (user.role === 'doan_sinh') {
          list.appendChild(chatRow({
            name: 'Ban Huynh Trưởng', sub: 'Gửi thư mới tới Ban Huynh Trưởng', tone: 'is-board',
            onClick: () => state.setTab('contact'),
          }));
        }
        (data.people || []).forEach((p) => {
          const parts = [ROLE_LABELS[p.role] || ''];
          if (p.role === 'doan_sinh' && p.branch) parts.push(p.branch);
          if (p.phapDanh) parts.push(`PD ${p.phapDanh}`);
          list.appendChild(chatRow({
            name: p.name, sub: parts.filter(Boolean).join(' · '),
            tone: p.role === 'doan_sinh' ? '' : 'is-staff', userId: p.id, photo: p.photo,
            onClick: () => openDmThread(state, p.id, p.name),
          }));
        });
        if (!list.children.length) list.appendChild(el('p', 'chat-empty', 'Chưa có thành viên nào.'));
        filterChatRows(state);
        return;
      }
      const { letters, dms, groups } = await fetchChatData();
      if (state.tab !== 'chats' || state.view) return;
      const items = [];
      (letters.letters || []).forEach((lt) => {
        const replies = lt.replies || [];
        const last = replies[replies.length - 1];
        const unread = user.role === 'doan_sinh' ? Boolean(lt.ds_unread) : !lt.is_seen;
        const name = user.role === 'doan_sinh' ? 'Ban Huynh Trưởng' : (lt.sender_name || 'Đoàn sinh');
        const lastText = last ? (last.body || '🖼 Ảnh') : lt.title;
        items.push({
          at: last ? last.created_at : lt.created_at,
          row: chatRow({
            name, sub: `${lt.title}${last ? ' · ' + lastText : ''}`, time: chatTimeLabel(last ? last.created_at : lt.created_at),
            unread, tone: user.role === 'doan_sinh' ? 'is-board' : '',
            onClick: () => openLetterThread(state, lt.id),
          }),
        });
      });
      (dms.threads || []).forEach((t) => {
        items.push({
          at: t.createdAt,
          row: chatRow({
            name: t.name, sub: t.preview, time: chatTimeLabel(t.createdAt), unread: t.unread > 0,
            tone: t.role === 'doan_sinh' ? '' : 'is-staff', userId: t.userId, photo: t.photo,
            onClick: () => openDmThread(state, t.userId, t.name),
          }),
        });
      });
      (groups.groups || []).forEach((g) => {
        items.push({
          at: g.createdAt,
          row: chatRow({
            name: `👥 ${g.name}`, sub: g.preview, time: chatTimeLabel(g.createdAt), unread: g.unread > 0,
            tone: 'is-group', onClick: () => openGroupThread(state, g.id),
          }),
        });
      });
      items.sort((a, b) => String(b.at).localeCompare(String(a.at)));
      list.replaceChildren(...items.map((i) => i.row));
      if (!items.length) {
        list.appendChild(el('p', 'chat-empty', 'Chưa có đoạn chat nào. Vào mục "Mọi người" để bắt đầu nhắn tin.'));
      }
      const unreadTotal = (letters.unreadCount || 0) + (dms.unreadCount || 0) + (groups.unreadCount || 0);
      state.badgeEl.textContent = String(unreadTotal);
      state.badgeEl.hidden = !unreadTotal;
      filterChatRows(state);
    } catch {
      list.replaceChildren(el('p', 'chat-empty', 'Không thể tải tin nhắn.'));
    }
  }

  function renderThreadShell(state, title, subtitle, onDeleteAll, person = null) {
    const { app } = state;
    app.replaceChildren();
    const head = el('header', 'chat-head chat-thread-head');
    const back = el('button', 'chat-icon-btn', '‹');
    back.type = 'button';
    back.setAttribute('aria-label', 'Quay lại danh sách');
    back.addEventListener('click', () => renderChatHome(state));
    const info = el('div', 'chat-thread-info');
    info.append(el('strong', '', title));
    if (subtitle) info.append(el('span', '', subtitle));
    if (person?.id) {
      const canCall = person.allowCall !== false;
      // Bấm vào tên hoặc ảnh: xem thông tin người đó đã công khai
      const who = el('button', 'chat-thread-who');
      who.type = 'button';
      who.setAttribute('aria-label', `Xem thông tin ${title}`);
      who.append(chatAvatar(title, 'is-small', person.id, person.photo), info);
      who.addEventListener('click', () => showPersonProfile(person.id));
      const callBtn = el('button', 'chat-icon-btn chat-call-btn', '📞');
      callBtn.type = 'button';
      callBtn.setAttribute('aria-label', `Gọi cho ${title}`);
      callBtn.title = 'Gọi điện';
      callBtn.addEventListener('click', () => gdptCall.start(person.id, title, person.photo));
      // Người nhận chặn gọi trong Cài đặt → không hiện nút gọi
      head.append(back, who, ...(canCall ? [callBtn] : []));
    } else {
      head.append(back, chatAvatar(title, 'is-small', person?.id, person?.photo), info);
    }
    if (onDeleteAll) {
      const del = smallButton('Xóa', 'is-danger');
      del.addEventListener('click', onDeleteAll);
      head.appendChild(del);
    }
    const msgs = el('div', 'chat-messages');
    app.append(head, msgs);
    return msgs;
  }

  function bubble(container, { mine, sender, title, body, item, recalled, actions = [], status }) {
    const wrap = el('div', `chat-bubble-wrap${mine ? ' is-mine' : ''}`);
    if (sender && !mine) wrap.appendChild(el('span', 'chat-sender', sender));
    const b = el('div', `chat-bubble${recalled ? ' is-recalled' : ''}`);
    if (title) b.appendChild(el('p', 'chat-bubble-title', title));
    if (body) b.appendChild(el('p', '', body));
    appendMessageImage(b, item);
    wrap.appendChild(b);
    const meta = el('div', 'chat-meta');
    if (item?.created_at || item?.createdAt) meta.appendChild(el('span', '', chatTimeLabel(item.created_at || item.createdAt)));
    if (status) meta.appendChild(el('span', '', status));
    actions.forEach((a) => meta.appendChild(a));
    wrap.appendChild(meta);
    container.appendChild(wrap);
  }

  function chatComposer(state, onSend) {
    const form = el('form', 'chat-composer');
    const picker = createAttachPicker();
    state.picker = picker;
    const input = el('textarea');
    input.rows = 1;
    input.placeholder = 'Nhắn tin...';
    input.maxLength = 2000;
    input.setAttribute('aria-label', 'Nội dung tin nhắn');
    bindEnterSubmit(input, form);
    const send = el('button', 'chat-send', 'Gửi');
    send.type = 'submit';
    form.append(picker.preview, ...picker.buttons, ...picker.inputs, input, send);
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const text = input.value.trim();
      if (!text && !picker.hasFile) return;
      send.disabled = true;
      state.busy = true;
      let ok = false;
      try {
        const attachmentId = await picker.upload((pct) => { send.textContent = `${pct}%`; });
        ok = await onSend(text, attachmentId);
      } catch (error) {
        window.alert(error.message);
      }
      state.busy = false;
      send.disabled = false;
      send.textContent = 'Gửi';
      if (ok) {
        input.value = '';
        picker.clear();
      }
    });
    state.app.appendChild(form);
    return input;
  }

  async function postJson(url, payload) {
    const res = await fetch(url, {
      method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      window.alert(data.error || 'Không gửi được tin nhắn.');
    }
    return res.ok;
  }

  async function openLetterThread(state, letterId, keepScroll = false) {
    state.view = { kind: 'letter', id: letterId };
    const user = signedInUser;
    const box = lettersBoxFor(user);
    let lt;
    try {
      const res = await fetch(`/api/letters?id=${letterId}${box ? `&box=${box}` : ''}`, { credentials: 'same-origin' });
      const data = await res.json();
      lt = (data.letters || []).find((item) => item.id === letterId);
      refreshLetterUnread(user);
    } catch { /* xử lý bên dưới */ }
    if (state.view?.kind !== 'letter' || state.view.id !== letterId) return;
    if (!lt) {
      renderChatHome(state);
      return;
    }
    const isStaff = ['huynh_truong', 'admin'].includes(user.role);
    const otherName = user.role === 'doan_sinh' ? 'Ban Huynh Trưởng' : (lt.sender_name || 'Đoàn sinh');
    const sub = isStaff && lt.sender_contact ? lt.sender_contact : '';
    const prevScroll = keepScroll ? state.app.querySelector('.chat-messages')?.scrollTop : null;
    const msgs = renderThreadShell(state, otherName, sub, isStaff ? async () => {
      if (await letterRequest(`/api/letters?id=${lt.id}`, { method: 'DELETE' }, `Xóa toàn bộ cuộc trò chuyện "${lt.title}"?`)) renderChatHome(state);
    } : null);
    const adminNote = (item) => (item.recalled && user.role === 'admin' ? ' (đã thu hồi — chỉ Admin xem được)' : '');
    const firstActions = [];
    if (!lt.recalled && user.role === 'doan_sinh' && lt.sender_id === user.id) {
      const recall = smallButton('Thu hồi');
      recall.addEventListener('click', async () => { if (await recallRequest({ letterId: lt.id })) openLetterThread(state, letterId, true); });
      firstActions.push(recall);
    }
    bubble(msgs, {
      mine: lt.sender_id === user.id, sender: lt.sender_name, item: lt, recalled: lt.recalled,
      title: `${lt.title}${adminNote(lt)}`, body: lt.body, actions: firstActions,
      status: lt.sender_id === user.id ? (lt.is_seen ? 'Đã xem' : 'Đã gửi') : '',
    });
    (lt.replies || []).forEach((rp) => {
      const actions = [];
      if (!rp.recalled && rp.sender_id === user.id && user.role === 'doan_sinh') {
        const recall = smallButton('Thu hồi');
        recall.addEventListener('click', async () => { if (await recallRequest({ replyId: rp.id })) openLetterThread(state, letterId, true); });
        actions.push(recall);
      }
      if (isStaff) {
        const del = smallButton('Xóa', 'is-danger');
        del.addEventListener('click', async () => {
          if (await letterRequest(`/api/letters/reply?id=${rp.id}`, { method: 'DELETE' }, 'Xóa tin nhắn này?')) openLetterThread(state, letterId, true);
        });
        actions.push(del);
      }
      bubble(msgs, {
        mine: rp.sender_id === user.id, sender: rp.sender_name, item: rp, recalled: rp.recalled,
        body: `${rp.body}${adminNote(rp)}`, actions,
      });
    });
    msgs.scrollTop = prevScroll ?? msgs.scrollHeight;
    const input = chatComposer(state, async (text, attachmentId) => {
      const ok = await postJson('/api/letters/reply', { letterId: lt.id, body: text, attachmentId });
      if (ok) openLetterThread(state, letterId);
      return ok;
    });
    if (!keepScroll && window.matchMedia('(min-width: 768px)').matches) input.focus();
  }

  // Thẻ nhật ký cuộc gọi trong đoạn chat (không thu hồi được; chỉ Admin xoá được)
  function callLogCard(m, person, canDelete, onChanged) {
    const missed = m.call.status === 'missed';
    const wrap = el('div', `chat-bubble-wrap${m.mine ? ' is-mine' : ''}`);
    const card = el('div', 'call-log');
    const icon = el('span', `call-log-icon${missed ? ' is-missed' : ''}`, missed ? '✕' : '↗');
    icon.setAttribute('aria-hidden', 'true');
    const text = el('div', 'call-log-text');
    const title = missed ? (m.mine ? 'Cuộc gọi thoại không được trả lời' : 'Đã nhỡ cuộc gọi thoại') : 'Cuộc gọi thoại';
    let sub;
    if (!missed) {
      const s = m.call.seconds || 0;
      sub = s < 60 ? `${s} giây` : `${Math.floor(s / 60)} phút${s % 60 ? ` ${s % 60} giây` : ''}`;
    } else {
      const t = parseChatTime(m.createdAt);
      sub = t ? `${t.getHours() % 12 || 12}:${String(t.getMinutes()).padStart(2, '0')} ${t.getHours() < 12 ? 'SA' : 'CH'}` : '';
    }
    text.append(el('strong', '', title), el('span', '', sub));
    const head = el('div', 'call-log-head');
    head.append(icon, text);
    const again = el('button', 'call-log-again', 'Gọi lại');
    again.type = 'button';
    again.addEventListener('click', () => gdptCall.start(person.id, person.name, person.photo));
    card.append(head);
    if (person.allowCall !== false) card.append(again);
    wrap.appendChild(card);
    if (canDelete) {
      const meta = el('div', 'chat-meta');
      const del = smallButton('Xoá');
      del.addEventListener('click', async () => {
        if (await letterRequest('/api/dm/recall', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: m.id }),
        }, 'Xoá nhật ký cuộc gọi này?')) onChanged();
      });
      meta.appendChild(del);
      wrap.appendChild(meta);
    }
    return wrap;
  }

  async function openDmThread(state, userId, name, keepScroll = false) {
    state.view = { kind: 'dm', id: userId };
    let data;
    try {
      const res = await fetch(`/api/dm/messages?with=${userId}`, { credentials: 'same-origin' });
      data = res.ok ? await res.json() : null;
      refreshLetterUnread(signedInUser);
    } catch { data = null; }
    if (state.view?.kind !== 'dm' || state.view.id !== userId) return;
    if (!data) {
      renderChatHome(state);
      return;
    }
    const person = data.person || { name };
    const prevScroll = keepScroll ? state.app.querySelector('.chat-messages')?.scrollTop : null;
    const prevDraft = state.app.querySelector('.chat-composer textarea')?.value || '';
    const msgs = renderThreadShell(state, person.name, ROLE_LABELS[person.role] || '', null, person);
    const messages = data.messages || [];
    if (!messages.length) msgs.appendChild(el('p', 'chat-empty', `Hãy gửi lời chào tới ${person.name}.`));
    const lastMine = [...messages].reverse().find((m) => m.mine);
    messages.forEach((m) => {
      if (m.call) {
        msgs.appendChild(callLogCard(m, person, data.canDeleteCalls, () => openDmThread(state, userId, name, true)));
        return;
      }
      const actions = [];
      if (m.mine && !m.recalled) {
        const recall = smallButton('Thu hồi');
        recall.addEventListener('click', async () => {
          if (await letterRequest('/api/dm/recall', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: m.id }),
          }, 'Thu hồi tin nhắn này?')) openDmThread(state, userId, name, true);
        });
        actions.push(recall);
      }
      bubble(msgs, {
        mine: m.mine, item: m, recalled: m.recalled, body: m.body, actions,
        status: m === lastMine ? (m.isRead ? 'Đã xem' : 'Đã gửi') : '',
      });
    });
    msgs.scrollTop = prevScroll ?? msgs.scrollHeight;
    const input = chatComposer(state, async (text, attachmentId) => {
      const ok = await postJson('/api/dm/send', { to: userId, body: text, attachmentId });
      if (ok) openDmThread(state, userId, name);
      return ok;
    });
    input.value = prevDraft;
    if (!keepScroll && window.matchMedia('(min-width: 768px)').matches) input.focus();
  }

  // Tự làm mới đoạn chat đang mở (khi không đang gõ)
  window.setInterval(() => {
    chatApps.forEach((state) => {
      if (!state.app.isConnected || !state.app.offsetParent || document.hidden) return;
      if (state.busy || state.picker?.hasFile) return;
      const typing = state.app.contains(document.activeElement) && document.activeElement.tagName === 'TEXTAREA'
        && document.activeElement.value.trim();
      if (typing) return;
      if (state.view?.kind === 'dm') openDmThread(state, state.view.id, '', true);
      else if (state.view?.kind === 'group') openGroupThread(state, state.view.id, true);
      else if (!state.view && state.tab === 'chats' && !state.search) loadChatList(state);
    });
  }, 10000);

  /* ==========================================================================
   * Nhóm chat
   * ========================================================================== */
  async function renderCreateGroup(state) {
    state.view = { kind: 'create-group' };
    const msgs = renderThreadShell(state, 'Tạo nhóm mới', 'Đặt tên và chọn thành viên', null);
    const form = el('form', 'group-create');
    const nameLabel = el('label', 'chat-field', 'Tên nhóm');
    const name = el('input');
    name.required = true;
    name.maxLength = 100;
    name.placeholder = 'Ví dụ: Ban Huynh Trưởng Thiếu';
    nameLabel.appendChild(name);
    const find = el('input', 'group-find');
    find.type = 'search';
    find.placeholder = '⌕ Tìm người để thêm';
    find.setAttribute('aria-label', 'Tìm người để thêm vào nhóm');
    const count = el('p', 'group-count', 'Đã chọn 0 người');
    const list = el('div', 'group-people', 'Đang tải…');
    const status = el('p', 'chat-contact-status');
    status.setAttribute('role', 'status');
    const submit = el('button', 'chat-send chat-contact-send', 'Tạo nhóm');
    submit.type = 'submit';
    form.append(nameLabel, find, count, list, status, submit);
    msgs.appendChild(form);
    try {
      const res = await fetch('/api/dm/people', { credentials: 'same-origin' });
      const data = await res.json();
      list.replaceChildren();
      (data.people || []).forEach((p) => {
        const row = el('label', 'group-person');
        const box = el('input');
        box.type = 'checkbox';
        box.value = p.id;
        box.addEventListener('change', () => {
          count.textContent = `Đã chọn ${list.querySelectorAll('input:checked').length} người`;
        });
        const info = el('span', 'group-person-info');
        info.append(el('strong', '', p.name), el('span', '', [ROLE_LABELS[p.role], p.branch].filter(Boolean).join(' · ')));
        row.dataset.search = normalizeVi(p.name);
        row.append(box, chatAvatar(p.name, 'is-small', p.id, p.photo), info);
        list.appendChild(row);
      });
    } catch {
      list.textContent = 'Không tải được danh sách.';
    }
    find.addEventListener('input', () => {
      const q = normalizeVi(find.value.trim());
      list.querySelectorAll('.group-person').forEach((r) => { r.hidden = Boolean(q) && !r.dataset.search.includes(q); });
    });
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const members = [...list.querySelectorAll('input:checked')].map((b) => Number(b.value));
      if (!members.length) { status.textContent = 'Vui lòng chọn ít nhất 1 người.'; return; }
      submit.disabled = true;
      status.textContent = 'Đang tạo nhóm…';
      try {
        const res = await fetch('/api/group/create', {
          method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: name.value.trim(), members }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error);
        openGroupThread(state, data.id);
      } catch (error) {
        status.textContent = error.message || 'Không tạo được nhóm.';
        submit.disabled = false;
      }
    });
  }

  function normalizeVi(text) {
    return String(text || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
  }

  async function openGroupThread(state, groupId, keepScroll = false) {
    state.view = { kind: 'group', id: groupId };
    let data;
    try {
      const res = await fetch(`/api/group/messages?id=${groupId}`, { credentials: 'same-origin' });
      data = res.ok ? await res.json() : null;
    } catch { data = null; }
    if (state.view?.kind !== 'group' || state.view.id !== groupId) return;
    if (!data) { renderChatHome(state); return; }
    const prevScroll = keepScroll ? state.app.querySelector('.chat-messages')?.scrollTop : null;
    const prevDraft = state.app.querySelector('.chat-composer textarea')?.value || '';
    const msgs = renderThreadShell(state, `👥 ${data.group.name}`, `${data.members.length} thành viên`, null);
    // Bấm vào tiêu đề nhóm: xem thành viên, rời nhóm
    const info = state.app.querySelector('.chat-thread-info');
    if (info) {
      info.classList.add('is-clickable');
      info.setAttribute('role', 'button');
      info.tabIndex = 0;
      info.addEventListener('click', () => showGroupMembers(state, data));
    }
    if (!data.messages.length) msgs.appendChild(el('p', 'chat-empty', 'Nhóm vừa được tạo. Hãy gửi lời chào!'));
    data.messages.forEach((m) => {
      const actions = [];
      if ((m.mine || signedInUser?.role === 'admin') && !m.recalled) {
        const recall = smallButton('Thu hồi');
        recall.addEventListener('click', async () => {
          if (await letterRequest('/api/group/recall', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: m.id }),
          }, 'Thu hồi tin nhắn này?')) openGroupThread(state, groupId, true);
        });
        actions.push(recall);
      }
      bubble(msgs, { mine: m.mine, sender: m.sender, item: m, recalled: m.recalled, body: m.body, actions });
    });
    msgs.scrollTop = prevScroll ?? msgs.scrollHeight;
    const input = chatComposer(state, async (text, attachmentId) => {
      const ok = await postJson('/api/group/send', { id: groupId, body: text, attachmentId });
      if (ok) openGroupThread(state, groupId);
      return ok;
    });
    input.value = prevDraft;
  }

  function showGroupMembers(state, data) {
    const dialog = document.createElement('dialog');
    dialog.className = 'modal-dialog person-dialog';
    const surface = el('div', 'dialog-surface');
    const header = el('div', 'dialog-header');
    const close = el('button', 'dialog-close', '✕');
    close.type = 'button';
    close.setAttribute('aria-label', 'Đóng');
    header.append(el('h3', '', data.group.name), close);
    const list = el('ul', 'group-member-list');
    data.members.forEach((m) => {
      const li = el('li', '');
      li.append(chatAvatar(m.name, 'is-small', m.id, m.photo), el('span', '', m.name + (m.id === signedInUser?.id ? ' (bạn)' : '')));
      list.appendChild(li);
    });
    const leave = el('button', 'btn btn-secondary btn-sm group-leave', 'Rời nhóm');
    leave.type = 'button';
    leave.addEventListener('click', async () => {
      if (!window.confirm(`Rời nhóm "${data.group.name}"?`)) return;
      if (await postJson('/api/group/leave', { id: data.group.id })) {
        dialog.close();
        renderChatHome(state);
      }
    });
    surface.append(header, el('p', 'muted-note', `${data.members.length} thành viên`), list, leave);
    dialog.append(surface);
    document.body.append(dialog);
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
    dialog.addEventListener('close', () => dialog.remove());
    dialog.showModal();
  }

  /* ==========================================================================
   * Xem thông tin công khai của một người (bấm vào tên hoặc ảnh trong đoạn chat)
   * ========================================================================== */
  async function showPersonProfile(userId, { full = false } = {}) {
    const dialog = document.createElement('dialog');
    dialog.className = 'modal-dialog person-dialog';
    const surface = el('div', 'dialog-surface');
    const header = el('div', 'dialog-header');
    const close = el('button', 'dialog-close', '✕');
    close.type = 'button';
    close.setAttribute('aria-label', 'Đóng');
    header.append(el('h3', '', 'Thông tin thành viên'), close);
    const body = el('div', 'person-body', 'Đang tải…');
    surface.append(header, body);
    dialog.append(surface);
    document.body.append(dialog);
    const done = () => dialog.close();
    close.addEventListener('click', done);
    dialog.addEventListener('click', (event) => { if (event.target === dialog) done(); });
    dialog.addEventListener('close', () => dialog.remove());
    dialog.showModal();
    try {
      const res = await fetch(`/api/dm/profile?id=${userId}${full ? '&full=1' : ''}`, { credentials: 'same-origin' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      const top = el('div', 'person-top');
      const who = el('div', 'person-who');
      who.append(el('strong', '', data.name), el('span', '', ROLE_LABELS[data.role] || ''));
      top.append(chatAvatar(data.name, 'is-large', data.id, data.photo), who);
      const list = el('dl', 'person-fields');
      const GENDER = { nam: 'Nam', nu: 'Nữ' };
      data.fields.forEach((f) => {
        let value = f.key === 'gender' ? (GENDER[f.value] || f.value) : String(f.value);
        if (f.key === 'birthDate') {
          const [y, m, d] = value.split('-');
          if (d) value = `${d}/${m}/${y}`;
        }
        const dd = el('dd', '');
        if (f.key === 'phone') {
          const a = el('a', '', value);
          a.href = `tel:${value.replace(/\s/g, '')}`;
          dd.append(a);
        } else dd.textContent = value;
        list.append(el('dt', '', f.label), dd);
      });
      body.replaceChildren(top);
      body.append(data.fields.length ? list : el('p', 'person-empty', 'Người này chưa công khai thông tin nào.'));
    } catch (error) {
      body.textContent = error.message || 'Không tải được thông tin.';
    }
  }

  /* ==========================================================================
   * Gọi thoại trên web (WebRTC). Tín hiệu đi qua /api/call/signal và /api/call/poll.
   * ========================================================================== */
  const gdptCall = (() => {
    const ICE = [{ urls: 'stun:stun.l.google.com:19302' }, { urls: 'stun:stun1.l.google.com:19302' }];
    let lastSignal = null; // null: chưa đồng bộ lần đầu
    let call = null; // { id, peerId, peerName, photo, pc, stream, role, state, startedAt, timerId, timeoutId }
    let pendingOffer = null;
    let ringTimer = null;
    let audioCtx = null;

    // Dùng <dialog> để nằm trên cùng, kể cả khi đang mở hộp Tin nhắn
    const overlay = document.createElement('dialog');
    overlay.className = 'call-overlay';
    overlay.setAttribute('aria-label', 'Cuộc gọi');
    overlay.addEventListener('cancel', (event) => event.preventDefault());
    const card = el('div', 'call-card');
    const avatarSlot = el('div', 'call-avatar-slot');
    const nameEl = el('strong', 'call-name');
    const statusEl = el('p', 'call-status');
    const actions = el('div', 'call-actions');
    const remoteAudio = document.createElement('audio');
    remoteAudio.autoplay = true;
    // Nút thu nhỏ: thu cuộc gọi về ô nhỏ góc dưới để vẫn thao tác trang bình thường
    const minBtn = el('button', 'call-min-btn', '⌄');
    minBtn.type = 'button';
    minBtn.setAttribute('aria-label', 'Thu nhỏ cuộc gọi');
    minBtn.title = 'Thu nhỏ';
    card.append(minBtn, avatarSlot, nameEl, statusEl, actions, remoteAudio);
    overlay.append(card);
    document.body.append(overlay);
    const mini = el('div', 'call-mini');
    // popover: nằm ở lớp trên cùng, không bị hộp Tin nhắn che
    const canPop = typeof mini.showPopover === 'function';
    if (canPop) mini.popover = 'manual';
    let miniShown = false;
    const setMini = (on) => {
      miniShown = on;
      if (canPop) {
        try { if (on) { mini.hidePopover(); mini.showPopover(); } else mini.hidePopover(); } catch { /* bỏ qua */ }
      } else mini.hidden = !on;
    };
    if (!canPop) mini.hidden = true;
    const miniOpen = el('button', 'call-mini-open');
    miniOpen.type = 'button';
    miniOpen.setAttribute('aria-label', 'Mở lại cuộc gọi');
    const miniName = el('strong', '');
    const miniStatus = el('span', '');
    miniOpen.append(el('span', 'call-mini-dot'), miniName, miniStatus);
    const miniEnd = el('button', 'call-mini-end', '📞');
    miniEnd.type = 'button';
    miniEnd.setAttribute('aria-label', 'Kết thúc cuộc gọi');
    mini.append(miniOpen, miniEnd);
    document.body.append(mini);
    new MutationObserver(() => { miniStatus.textContent = statusEl.textContent; })
      .observe(statusEl, { childList: true, characterData: true, subtree: true });
    const minimize = () => {
      if (!overlay.open) return;
      miniName.textContent = nameEl.textContent;
      miniStatus.textContent = statusEl.textContent;
      overlay.close();
      document.body.classList.remove('call-open');
      setMini(true);
    };
    // Mở hộp thoại khác (vd. Tin nhắn) thì đưa ô thu nhỏ lên trên lại
    new MutationObserver(() => { if (miniShown) setMini(true); })
      .observe(document.body, { subtree: true, attributes: true, attributeFilter: ['open'] });
    const expand = () => {
      setMini(false);
      if (!overlay.open) overlay.showModal();
      document.body.classList.add('call-open');
    };
    minBtn.addEventListener('click', minimize);
    miniOpen.addEventListener('click', expand);
    miniEnd.addEventListener('click', () => hangUp());

    // Bong bóng góc dưới phải: báo cuộc gọi đến khi đang ở trang khác (không mở Tin nhắn)
    const bubble = el('button', 'call-bubble');
    bubble.type = 'button';
    bubble.hidden = true;
    const bubbleText = el('span', 'call-bubble-text');
    const bubbleAvatar = el('span', 'call-bubble-avatar');
    bubble.append(bubbleText, bubbleAvatar);
    document.body.append(bubble);
    const hideBubble = () => { bubble.hidden = true; };
    const inMessages = () => [...chatApps].some((st) => st.app.isConnected && st.app.offsetParent);
    const showIncoming = (sig) => {
      show(sig.from, sig.fromName, sig.photo, 'Đang gọi cho bạn…');
      actions.replaceChildren(
        roundBtn('Từ chối', '📞', 'is-end', () => hangUp('Đã từ chối cuộc gọi')),
        roundBtn('Nghe', '📞', 'is-accept', accept),
      );
    };
    bubble.addEventListener('click', () => {
      const sig = pendingOffer;
      hideBubble();
      if (!sig) return;
      // Mở Tin nhắn, vào đoạn chat với người gọi, rồi hiện hộp Nghe / Từ chối
      openMessagesDialog();
      if (dialogChat) openDmThread(dialogChat, sig.from, sig.fromName);
      showIncoming(sig);
    });

    const roundBtn = (label, icon, cls, onClick) => {
      const wrap = el('div', 'call-btn-wrap');
      const b = el('button', `call-btn ${cls}`, icon);
      b.type = 'button';
      b.setAttribute('aria-label', label);
      b.addEventListener('click', onClick);
      wrap.append(b, el('span', '', label));
      return wrap;
    };
    const fmt = (sec) => `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;

    const send = (to, callId, kind, payload = '') => fetch('/api/call/signal', {
      method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ to, callId, kind, payload }),
    }).then((r) => r.ok).catch(() => false);

    // Tiếng chuông đơn giản bằng Web Audio (không cần file âm thanh)
    const ring = (on, incoming = true) => {
      window.clearInterval(ringTimer);
      ringTimer = null;
      if (!on) return;
      const beep = () => {
        try {
          audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
          const t = audioCtx.currentTime;
          [0, 0.45].forEach((offset) => {
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.frequency.value = incoming ? 660 : 440;
            gain.gain.setValueAtTime(0.0001, t + offset);
            gain.gain.exponentialRampToValueAtTime(0.18, t + offset + 0.03);
            gain.gain.exponentialRampToValueAtTime(0.0001, t + offset + 0.35);
            osc.connect(gain).connect(audioCtx.destination);
            osc.start(t + offset);
            osc.stop(t + offset + 0.4);
          });
        } catch { /* trình duyệt chặn âm thanh thì bỏ qua */ }
        if (incoming && navigator.vibrate) navigator.vibrate([300, 150, 300]);
      };
      beep();
      ringTimer = window.setInterval(beep, 2500);
    };

    const show = (peerId, peerName, photo, status) => {
      avatarSlot.replaceChildren(chatAvatar(peerName, 'is-large', peerId, photo));
      nameEl.textContent = peerName;
      statusEl.textContent = status;
      setMini(false);
      if (!overlay.open) overlay.showModal();
      document.body.classList.add('call-open');
    };
    const hide = () => {
      hideBubble();
      setMini(false);
      if (overlay.open) overlay.close();
      document.body.classList.remove('call-open');
    };

    const cleanup = (message) => {
      ring(false);
      if (call) {
        window.clearInterval(call.timerId);
        window.clearTimeout(call.timeoutId);
        call.pc?.close();
        call.stream?.getTracks().forEach((t) => t.stop());
      }
      remoteAudio.srcObject = null;
      call = null;
      // Làm mới đoạn chat đang mở để thấy ngay dòng nhật ký cuộc gọi
      window.setTimeout(() => chatApps.forEach((st) => {
        if (st.view?.kind === 'dm' && st.app.isConnected) openDmThread(st, st.view.id, '', true);
      }), 1200);
      const wasBubble = !bubble.hidden;
      pendingOffer = null;
      hideBubble();
      if (message && wasBubble) {
        hide();
      } else if (message) {
        statusEl.textContent = message;
        actions.replaceChildren();
        window.setTimeout(() => { if (!call && !pendingOffer) hide(); }, 1800);
      } else hide();
    };

    const hangUp = (message = 'Đã kết thúc cuộc gọi') => {
      if (call) send(call.peerId, call.id, 'end');
      else if (pendingOffer) send(pendingOffer.from, pendingOffer.callId, 'reject');
      cleanup(message);
    };

    const inCallActions = () => {
      const mute = roundBtn('Tắt mic', '🎙', 'is-muted-toggle', () => {
        const track = call?.stream?.getAudioTracks()[0];
        if (!track) return;
        track.enabled = !track.enabled;
        mute.querySelector('button').classList.toggle('is-off', !track.enabled);
        mute.querySelector('span').textContent = track.enabled ? 'Tắt mic' : 'Bật mic';
      });
      actions.replaceChildren(mute, roundBtn('Kết thúc', '📞', 'is-end', () => hangUp()));
    };

    const waitIce = (pc) => new Promise((resolve) => {
      if (pc.iceGatheringState === 'complete') { resolve(); return; }
      const t = window.setTimeout(resolve, 4000);
      pc.addEventListener('icegatheringstatechange', () => {
        if (pc.iceGatheringState === 'complete') { window.clearTimeout(t); resolve(); }
      });
    });

    const makePeer = () => {
      const pc = new RTCPeerConnection({ iceServers: ICE });
      pc.addEventListener('track', (event) => { remoteAudio.srcObject = event.streams[0]; });
      pc.addEventListener('connectionstatechange', () => {
        if (!call || call.pc !== pc) return;
        if (pc.connectionState === 'connected' && call.state !== 'live') {
          call.state = 'live';
          ring(false);
          window.clearTimeout(call.timeoutId);
          call.startedAt = Date.now();
          statusEl.textContent = '00:00';
          call.timerId = window.setInterval(() => {
            statusEl.textContent = fmt(Math.round((Date.now() - call.startedAt) / 1000));
          }, 1000);
          inCallActions();
        } else if (pc.connectionState === 'failed') {
          hangUp(call.state === 'live' ? 'Mất kết nối, cuộc gọi đã kết thúc' : 'Không kết nối được. Vui lòng thử lại hoặc đổi mạng wifi/4G.');
        } else if (pc.connectionState === 'disconnected' && call.state === 'live') {
          // Mạng chập chờn: chờ 8 giây, vẫn mất thì kết thúc
          statusEl.textContent = 'Đang kết nối lại…';
          window.setTimeout(() => {
            if (call?.pc === pc && pc.connectionState !== 'connected') hangUp('Mất kết nối, cuộc gọi đã kết thúc');
          }, 8000);
        }
      });
      return pc;
    };

    const getMic = async () => {
      if (!navigator.mediaDevices?.getUserMedia || !window.RTCPeerConnection) {
        throw new Error('Trình duyệt này chưa hỗ trợ gọi điện. Vui lòng dùng Chrome, Safari hoặc Cốc Cốc bản mới.');
      }
      try {
        return await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      } catch {
        throw new Error('Chưa cho phép dùng micro. Hãy bấm "Cho phép" micro cho trang này rồi gọi lại.');
      }
    };

    async function start(peerId, peerName, photo) {
      if (call || pendingOffer) return;
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
      call = { id, peerId, peerName, photo, role: 'caller', state: 'calling' };
      show(peerId, peerName, photo, 'Đang kết nối…');
      actions.replaceChildren(roundBtn('Huỷ', '📞', 'is-end', () => hangUp('Đã huỷ cuộc gọi')));
      try {
        const stream = await getMic();
        if (!call || call.id !== id) { stream.getTracks().forEach((t) => t.stop()); return; }
        call.stream = stream;
        const pc = makePeer();
        call.pc = pc;
        stream.getTracks().forEach((t) => pc.addTrack(t, stream));
        await pc.setLocalDescription(await pc.createOffer());
        await waitIce(pc);
        if (!call || call.id !== id) return;
        if (!(await send(peerId, id, 'offer', JSON.stringify(pc.localDescription)))) throw new Error('Không gọi được người này.');
        statusEl.textContent = 'Đang gọi…';
        ring(true, false);
        call.timeoutId = window.setTimeout(() => hangUp('Không có người nghe máy'), 45000);
      } catch (error) {
        if (call?.id === id) cleanup(error.message || 'Không gọi được.');
      }
    }

    async function accept() {
      const offer = pendingOffer;
      if (!offer) return;
      ring(false);
      pendingOffer = null;
      call = { id: offer.callId, peerId: offer.from, peerName: offer.fromName, photo: offer.photo, role: 'callee', state: 'connecting' };
      statusEl.textContent = 'Đang kết nối…';
      actions.replaceChildren(roundBtn('Kết thúc', '📞', 'is-end', () => hangUp()));
      try {
        const stream = await getMic();
        call.stream = stream;
        const pc = makePeer();
        call.pc = pc;
        stream.getTracks().forEach((t) => pc.addTrack(t, stream));
        await pc.setRemoteDescription(JSON.parse(offer.payload));
        await pc.setLocalDescription(await pc.createAnswer());
        await waitIce(pc);
        if (!call || call.id !== offer.callId) return;
        await send(offer.from, offer.callId, 'answer', JSON.stringify(pc.localDescription));
        call.timeoutId = window.setTimeout(() => {
          if (call && call.state !== 'live') hangUp('Không kết nối được. Vui lòng thử lại hoặc đổi mạng wifi/4G.');
        }, 30000);
      } catch (error) {
        send(offer.from, offer.callId, 'reject');
        cleanup(error.message || 'Không nghe được cuộc gọi.');
      }
    }

    async function handle(sig) {
      if (sig.kind === 'offer') {
        if (call || pendingOffer) { send(sig.from, sig.callId, 'busy'); return; }
        pendingOffer = sig;
        if (inMessages()) {
          showIncoming(sig);
        } else {
          bubbleText.textContent = `📞 ${sig.fromName} đang gọi đến…`;
          bubbleAvatar.replaceChildren(chatAvatar(sig.fromName, '', sig.from, sig.photo));
          bubble.setAttribute('aria-label', `${sig.fromName} đang gọi đến. Bấm để nghe máy`);
          bubble.hidden = false;
        }
        ring(true, true);
        return;
      }
      const sameCall = (call && call.id === sig.callId) || (pendingOffer && pendingOffer.callId === sig.callId);
      if (!sameCall) return;
      if (sig.kind === 'answer' && call?.role === 'caller' && call.pc) {
        ring(false);
        statusEl.textContent = 'Đang kết nối…';
        try { await call.pc.setRemoteDescription(JSON.parse(sig.payload)); } catch { hangUp('Không kết nối được.'); }
      } else if (sig.kind === 'reject') {
        cleanup('Người nhận đã từ chối cuộc gọi');
      } else if (sig.kind === 'busy') {
        cleanup('Người nhận đang bận cuộc gọi khác');
      } else if (sig.kind === 'end') {
        cleanup(pendingOffer ? 'Cuộc gọi nhỡ' : 'Cuộc gọi đã kết thúc');
      }
    }

    async function poll() {
      if (!signedInUser || IS_FILE_PROTOCOL) return;
      try {
        const res = await fetch(`/api/call/poll?after=${lastSignal ?? 0}`, { credentials: 'same-origin' });
        if (!res.ok) return;
        const data = await res.json();
        const first = lastSignal === null;
        lastSignal = Math.max(lastSignal ?? 0, data.last || 0);
        // Lần đầu mở trang: chỉ nhận lời mời gọi còn mới (đang đổ chuông), bỏ qua tín hiệu cũ
        const signals = first ? data.signals.filter((s) => s.kind === 'offer').slice(-1) : data.signals;
        if (first && signals.length) {
          const ended = data.signals.some((s) => s.callId === signals[0].callId && s.kind !== 'offer');
          if (ended) return;
        }
        for (const sig of signals) await handle(sig);
      } catch { /* mất mạng: thử lại ở lần sau */ }
    }
    window.setInterval(poll, 2000);
    // Đóng hoặc rời trang khi đang gọi: báo cho bên kia bằng sendBeacon (vẫn gửi được khi trang đang đóng)
    window.addEventListener('pagehide', () => {
      const target = call ? { to: call.peerId, callId: call.id, kind: 'end' }
        : pendingOffer ? { to: pendingOffer.from, callId: pendingOffer.callId, kind: 'reject' } : null;
      if (target) navigator.sendBeacon('/api/call/signal', new Blob([JSON.stringify({ ...target, payload: '' })], { type: 'application/json' }));
    });
    return { start, poll };
  })();

  // Thanh báo khi Admin đang truy cập tài khoản người khác
  (async () => {
    try {
      const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
      const data = await res.json();
      if (!data.user?.impersonatedBy) return;
      const bar = el('div', 'impersonate-bar');
      bar.setAttribute('role', 'status');
      bar.append(el('span', '', `👁 Admin đang xem tài khoản: ${data.user.fullName}`));
      const back = el('button', 'impersonate-back', 'Quay lại Admin');
      back.type = 'button';
      back.addEventListener('click', async () => {
        back.disabled = true;
        await fetch('/api/admin/impersonate/stop', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        window.location.href = `${homePath}?trang=quan-ly-doan-sinh`;
      });
      bar.append(back);
      document.body.prepend(bar);
      document.body.classList.add('is-impersonating');
    } catch { /* bỏ qua */ }
  })();

  const myMessagesBtn = document.getElementById('my-messages-link');
  const myMessagesDialog = document.getElementById('my-messages-dialog');
  const myMessagesList = document.getElementById('my-messages-list');
  let dialogChat = null;
  let pageChat = null;

  function openMessagesDialog() {
    if (!myMessagesDialog) return;
    accountMenu.open = false;
    if (!myMessagesDialog.open) myMessagesDialog.showModal();
    if (dialogChat) chatApps.delete(dialogChat);
    dialogChat = mountChatApp(myMessagesList, { closable: true });
  }

  if (myMessagesBtn) myMessagesBtn.addEventListener('click', openMessagesDialog);

  function openPendingHtDialog() {
    const dlg = document.getElementById('pending-ht-dialog');
    const status = document.getElementById('pending-ht-status');
    const btn = document.getElementById('pending-ht-request-btn');
    if (status) status.textContent = '';
    if (btn) btn.disabled = false;
    const fastNote = document.getElementById('pending-ht-fast');
    if (fastNote) fastNote.hidden = true;
    if (dlg) dlg.showModal();
  }

  for (const link of [trackingNavLink, staffToolsLink]) {
    if (!link) continue;
    link.addEventListener('click', (event) => {
      if (signedInUser?.role === 'doan_sinh' && signedInUser?.requestedRole === 'huynh_truong') {
        event.preventDefault();
        accountMenu.open = false;
        openPendingHtDialog();
      }
    });
  }

  const pendingHtRequestBtn = document.getElementById('pending-ht-request-btn');
  if (pendingHtRequestBtn) {
    pendingHtRequestBtn.addEventListener('click', async () => {
      pendingHtRequestBtn.disabled = true;
      const status = document.getElementById('pending-ht-status');
      if (status) status.textContent = 'Đang gửi yêu cầu...';
      try {
        const res = await fetch('/api/request-huynh-truong-access', {
          method: 'POST',
          credentials: 'same-origin',
        });
        const data = await res.json();
        if (status) status.textContent = data.message || data.error || 'Đã gửi yêu cầu.';
        const fastNote = document.getElementById('pending-ht-fast');
        if (fastNote) fastNote.hidden = !res.ok;
      } catch {
        if (status) status.textContent = 'Không thể gửi yêu cầu. Vui lòng thử lại.';
        pendingHtRequestBtn.disabled = false;
      }
    });
  }

  async function checkPendingHuynhTruong() {
    try {
      const res = await fetch('/api/members', { credentials: 'same-origin' });
      if (!res.ok) return;
      const data = await res.json();
      const pending = (data.members || []).filter((m) => m.role === 'doan_sinh' && m.requestedRole === 'huynh_truong');
      if (!pending.length) {
        sessionStorage.removeItem('gdpt_pending_ht_notified');
        return;
      }
      const key = pending.map((m) => m.id).join(',');
      if (sessionStorage.getItem('gdpt_pending_ht_notified') === key) return;
      sessionStorage.setItem('gdpt_pending_ht_notified', key);
      const names = pending.map((m) => `${m.fullName} (${m.email || m.phone || 'ID ' + m.id})`).join('\n- ');
      if (window.confirm(`Thông báo duyệt Huynh trưởng:\nHiện có ${pending.length} tài khoản đăng ký Huynh trưởng đang chờ duyệt:\n- ${names}\n\nNhấn OK để đến trang Quản trị duyệt ngay.`)) {
        if (page !== 'management') window.location.assign('?trang=quan-ly-doan-sinh');
      }
    } catch {
      // Ignore network errors during background check
    }
  }

  /* Xin quyền micro để gọi điện trên web */
  function micPermissionButton() {
    const wrap = el('div', 'mic-permission');
    const btn = el('button', 'btn btn-secondary btn-sm', '🎤 Cấp quyền micro');
    btn.type = 'button';
    const note = el('p', 'muted-note', '');
    const show = (state) => {
      note.textContent = state === 'granted' ? '✅ Đã cấp quyền micro, có thể gọi điện.'
        : state === 'denied' ? '⛔ Micro đang bị chặn. Bấm biểu tượng ổ khoá cạnh địa chỉ trang → Micro → Cho phép, rồi tải lại trang.'
          : 'Chưa cấp quyền micro. Bấm nút để cho phép.';
      btn.hidden = state === 'granted';
    };
    navigator.permissions?.query({ name: 'microphone' })
      .then((st) => { show(st.state); st.onchange = () => show(st.state); })
      .catch(() => show('prompt'));
    btn.addEventListener('click', async () => {
      if (!navigator.mediaDevices?.getUserMedia) {
        note.textContent = 'Trình duyệt này chưa hỗ trợ gọi điện. Vui lòng dùng Chrome, Safari hoặc Cốc Cốc bản mới.';
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((t) => t.stop());
        show('granted');
      } catch {
        show('denied');
      }
    });
    wrap.append(btn, note);
    return wrap;
  }

  /* Cài đặt → Quyền riêng tư & thông tin thành viên */
  async function loadSettingsPage() {
    const fieldsBox = document.getElementById('privacy-fields');
    const status = document.getElementById('privacy-status');
    const directoryList = document.getElementById('directory-list');
    const directoryNote = document.getElementById('directory-note');
    if (!fieldsBox) return;
    try {
      const res = await fetch('/api/privacy', { credentials: 'same-origin' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Không tải được cài đặt.');
      fieldsBox.replaceChildren(...Object.entries(data.fields).map(([key, label]) => {
        const row = document.createElement('fieldset');
        row.className = 'privacy-row';
        const legend = document.createElement('legend');
        legend.textContent = label;
        row.appendChild(legend);
        const choices = key === 'allowCall'
          ? [['public', 'Cho phép gọi'], ['private', 'Chặn gọi']]
          : [['public', 'Công khai'], ['private', 'Riêng tư']];
        choices.forEach(([value, text]) => {
          const lab = document.createElement('label');
          const input = document.createElement('input');
          input.type = 'radio';
          input.name = key;
          input.value = value;
          input.checked = (value === 'public') === Boolean(data.settings[key]);
          lab.append(input, ' ' + text);
          row.appendChild(lab);
        });
        if (key === 'allowCall') row.appendChild(micPermissionButton());
        return row;
      }));
    } catch (error) {
      if (status) status.textContent = error.message;
    }
    await loadDirectory();

    async function loadDirectory() {
      try {
        const res = await fetch('/api/directory', { credentials: 'same-origin' });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Không tải được danh sách.');
        directoryNote.textContent = data.seeAll
          ? 'Bạn là Admin nên xem được tất cả thông tin của mọi thành viên.'
          : 'Chỉ hiển thị những thông tin mà thành viên đã để Công khai.';
        const keys = Object.keys(data.fields);
        const wrap = document.createElement('div');
        wrap.className = 'tracking-table-wrap';
        const table = document.createElement('table');
        table.className = 'tracking-table';
        const head = document.createElement('tr');
        ['Họ và tên', 'Vai trò', ...keys.map((k) => data.fields[k])].forEach((t) => {
          const th = document.createElement('th');
          th.textContent = t;
          head.appendChild(th);
        });
        const thead = document.createElement('thead');
        thead.appendChild(head);
        const tbody = document.createElement('tbody');
        data.members.forEach((m) => {
          const tr = document.createElement('tr');
          const values = [m.fullName + (m.isSelf ? ' (bạn)' : ''), roleLabel(m)];
          keys.forEach((k) => {
            if (!(k in m)) values.push('🔒 Riêng tư');
            else if (k === 'gender') values.push(m.gender === 'nam' ? 'Nam' : m.gender === 'nu' ? 'Nữ' : '—');
            else if (k === 'branch') values.push(branchLabel(m));
            else if (k === 'birthDate' && m.birthDate) values.push(m.birthDate.split('-').reverse().join('/'));
            else values.push(m[k] === '' || m[k] == null ? '—' : String(m[k]));
          });
          values.forEach((v) => {
            const td = document.createElement('td');
            td.textContent = v;
            if (v === '🔒 Riêng tư') td.className = 'is-private';
            tr.appendChild(td);
          });
          tbody.appendChild(tr);
        });
        table.append(thead, tbody);
        wrap.appendChild(table);
        directoryList.replaceChildren(wrap);
      } catch (error) {
        directoryList.textContent = error.message;
      }
    }

    const form = document.getElementById('privacy-form');
    if (form && !form.dataset.bound) {
      form.dataset.bound = '1';
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const settings = {};
        form.querySelectorAll('input[type="radio"]:checked').forEach((input) => {
          settings[input.name] = input.value === 'public';
        });
        status.textContent = 'Đang lưu…';
        try {
          const res = await fetch('/api/privacy', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({ settings }),
          });
          const data = await res.json();
          status.textContent = data.message || data.error || '';
          if (res.ok) await loadDirectory();
        } catch {
          status.textContent = 'Không kết nối được máy chủ. Vui lòng thử lại.';
        }
      });
    }
  }

  /* Tổng quan (Huynh trưởng / Admin) */
  function renderOverviewChart(data) {
    const box = document.getElementById('overview-chart');
    const W = 600; const H = 140; const padX = 18; const top = 20; const bottom = 22;
    const known = data.months.filter((v) => v !== null);
    const max = Math.max(...known, 1);
    const min = Math.min(...known, 0);
    const span = Math.max(max - min, 1);
    const x = (i) => padX + (i * (W - padX * 2)) / 11;
    const y = (v) => top + (1 - (v - min) / span) * (H - top - bottom);
    const NS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.setAttribute('aria-hidden', 'true');
    const add = (tag, attrs, text) => {
      const el = document.createElementNS(NS, tag);
      Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
      if (text !== undefined) el.textContent = text;
      svg.appendChild(el);
      return el;
    };
    const points = data.months.map((v, i) => (v === null ? null : [x(i), y(v), v]));
    const drawn = points.filter(Boolean);
    if (drawn.length > 1) {
      const line = drawn.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' L');
      add('path', { d: `M${drawn[0][0]},${H - bottom} L${line} L${drawn[drawn.length - 1][0]},${H - bottom} Z`, fill: 'rgba(255,255,255,0.14)' });
      add('path', { d: `M${line}`, fill: 'none', stroke: '#e4f2bc', 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    }
    points.forEach((p, i) => {
      const isNow = i === data.currentMonth - 1;
      if (p) {
        add('circle', { cx: p[0], cy: p[1], r: isNow ? 4 : 3, fill: isNow ? '#fff' : '#e4f2bc' });
        add('text', { x: p[0], y: p[1] - 8, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': isNow ? 800 : 600, fill: '#fff' }, String(p[2]));
      }
      add('text', { x: x(i), y: H - 6, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': isNow ? 800 : 500, fill: isNow ? '#fff' : 'rgba(255,255,255,0.78)' }, `T${i + 1}`);
    });
    box.replaceChildren(svg);
    document.getElementById('overview-chart-caption').textContent = `Biểu đồ 12 tháng · Năm ${data.year}`;
  }

  async function askOverview(question) {
    const box = document.getElementById('overview-answer');
    if (!box) return;
    box.hidden = false;
    box.replaceChildren();
    const asked = document.createElement('p');
    asked.className = 'overview-asked';
    asked.textContent = `Bạn hỏi: “${question}”`;
    box.appendChild(asked);
    try {
      const res = await fetch(`/api/overview/search?q=${encodeURIComponent(question)}`, { credentials: 'same-origin' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Không trả lời được.');
      const title = document.createElement('h3');
      title.textContent = data.title;
      box.appendChild(title);
      if (data.items.length) {
        const list = document.createElement('ul');
        list.className = 'overview-answer-list';
        data.items.forEach((item) => {
          const li = document.createElement('li');
          const main = document.createElement('strong');
          main.textContent = item.primary;
          const sub = document.createElement('span');
          sub.textContent = item.rank && /liên tục/.test(item.secondary) ? `🔥 ${item.secondary}` : item.secondary;
          if (item.initials) {
            li.className = 'overview-rank-row';
            const avatar = document.createElement('span');
            avatar.className = `overview-avatar overview-badge-${item.avatarKey || 'thieu'}`;
            avatar.textContent = item.initials;
            const text = document.createElement('div');
            text.className = 'overview-rank-text';
            text.append(main, sub);
            const right = document.createElement('div');
            right.className = 'overview-rank-right';
            const big = document.createElement('strong');
            big.textContent = item.right;
            if (item.rightTone) big.dataset.tone = item.rightTone;
            right.appendChild(big);
            if (item.rightSub) {
              const small = document.createElement('span');
              small.textContent = item.rightSub;
              right.appendChild(small);
            }
            if (item.rank) {
              const rank = document.createElement('span');
              rank.className = `overview-rank overview-rank-${Math.min(item.rank, 4)}`;
              rank.textContent = String(item.rank);
              li.append(rank, avatar, text, right);
            } else {
              li.append(avatar, text, right);
            }
          } else {
            li.append(main, sub);
          }
          list.appendChild(li);
        });
        box.appendChild(list);
      }
      if (data.table) {
        const tbl = document.createElement('div');
        tbl.className = 'overview-compare';
        const head = document.createElement('div');
        head.className = 'overview-compare-row overview-compare-head';
        head.append(document.createElement('span'));
        data.table.columns.forEach((c) => {
          const cell = document.createElement('span');
          cell.textContent = c;
          head.appendChild(cell);
        });
        head.append(document.createElement('span'));
        tbl.appendChild(head);
        data.table.rows.forEach((row) => {
          const line = document.createElement('div');
          line.className = 'overview-compare-row';
          const label = document.createElement('span');
          label.textContent = row.label;
          const a = document.createElement('span');
          a.textContent = row.a;
          const b = document.createElement('strong');
          b.textContent = row.b;
          const pill = document.createElement('span');
          pill.className = `overview-delta overview-delta-${row.delta.trend}`;
          pill.textContent = row.delta.text;
          line.append(label, a, b, pill);
          tbl.appendChild(line);
        });
        box.appendChild(tbl);
      }
      if (data.note) {
        const note = document.createElement('p');
        note.className = 'overview-answer-note';
        note.textContent = data.note;
        box.appendChild(note);
      }
    } catch (error) {
      const err = document.createElement('p');
      err.className = 'overview-answer-note';
      err.textContent = error.message;
      box.appendChild(err);
    }
  }

  const overviewSearchForm = document.getElementById('overview-search-form');
  if (overviewSearchForm) {
    const input = document.getElementById('overview-search-input');
    overviewSearchForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const question = input.value.trim();
      if (question) askOverview(question);
    });
    document.querySelectorAll('#overview-chips .overview-chip').forEach((chip) => {
      chip.addEventListener('click', () => {
        input.value = chip.textContent.trim();
        askOverview(input.value);
      });
    });
  }

  // Tab Tổng quan / Báo cáo
  document.querySelectorAll('.overview-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('.overview-tab').forEach((t) => {
        const on = t === tab;
        t.setAttribute('aria-selected', String(on));
        document.getElementById(t.dataset.panel).hidden = !on;
      });
    });
  });

  function renderOverviewReport(r) {
    const row = (cells, bold) => {
      const tr = document.createElement('tr');
      if (bold) tr.className = 'report-total';
      cells.forEach((c) => {
        const td = document.createElement('td');
        if (c instanceof Node) td.append(c); else td.textContent = c;
        tr.append(td);
      });
      return tr;
    };
    const pill = (diff, unit = '', downGood = false) => {
      if (diff == null || diff === 0) return '';
      const span = el('span', 'report-pill', `${diff > 0 ? '▲ +' : '▼ '}${diff}${unit}`);
      span.dataset.trend = (diff > 0) !== downGood ? 'up' : 'down';
      return span;
    };
    const pct = (v) => (v == null ? '–' : `${v}%`);
    document.getElementById('report-roster').replaceChildren(
      ...r.roster.map((b) => row([b.label, b.nam, b.nu, el('strong', '', String(b.total))])),
      row(['Tổng cộng', r.total.nam, r.total.nu, String(r.total.total)], true));
    document.getElementById('report-roster-foot').textContent = `Tạm nghỉ ${r.tamNghi} · Nghỉ hẳn ${r.nghiHan}`;
    const c = r.compare;
    document.getElementById('report-compare-title').textContent = `So với cùng kỳ ${c.lastYear}`;
    document.getElementById('report-y1').textContent = c.lastYear;
    document.getElementById('report-y2').textContent = c.thisYear;
    const diff = (k) => (c.now[k] == null || c.before[k] == null ? null : c.now[k] - c.before[k]);
    document.getElementById('report-compare').replaceChildren(
      row(['Đoàn sinh', c.before.doanSinh, el('strong', '', String(c.now.doanSinh)), pill(diff('doanSinh'))]),
      row(['Huynh trưởng', c.before.huynhTruong, el('strong', '', String(c.now.huynhTruong)), pill(diff('huynhTruong'))]),
      row(['Vào mới', c.before.vaoMoi, el('strong', '', String(c.now.vaoMoi)), pill(diff('vaoMoi'))]),
      row(['Nghỉ', c.before.nghi, el('strong', '', String(c.now.nghi)), pill(diff('nghi'), '', true)]),
      row(['Tham gia', pct(c.before.thamGia), el('strong', '', pct(c.now.thamGia)), pill(diff('thamGia'), '%')]));
    document.getElementById('report-rates').replaceChildren(...r.rates.map((x) => row([
      x.label, el('strong', '', pct(x.value)), pill(x.value == null || x.prev == null ? null : x.value - x.prev, '%')])));
  }

  async function loadOverview() {
    const status = document.getElementById('overview-status');
    const grid = document.getElementById('overview-grid');
    if (!status || !grid) return;
    status.textContent = 'Đang tải tổng quan...';
    try {
      const res = await fetch('/api/overview', { credentials: 'same-origin' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Không tải được tổng quan.');
      document.getElementById('overview-total').textContent = String(data.total);
      const change = document.getElementById('overview-change');
      const sign = data.change > 0 ? '▲ +' : data.change < 0 ? '▼ ' : '● ';
      change.textContent = `${sign}${data.change}`;
      change.dataset.trend = data.change > 0 ? 'up' : data.change < 0 ? 'down' : 'flat';
      renderOverviewChart(data);
      if (data.report) renderOverviewReport(data.report);
      const list = document.getElementById('overview-branches');
      list.replaceChildren();
      data.branches.forEach((b) => {
        const li = document.createElement('li');
        li.className = 'overview-branch';
        const badge = document.createElement('span');
        badge.className = `overview-badge overview-badge-${b.key}`;
        badge.textContent = String(b.total);
        const info = document.createElement('div');
        const name = document.createElement('strong');
        name.textContent = b.label;
        const sub = document.createElement('p');
        sub.textContent = `${b.nam} nam · ${b.nu} nữ`;
        info.append(name, sub);
        li.append(badge, info);
        list.appendChild(li);
      });
      // Danh sách tất cả đoàn sinh, chia theo ngành
      const membersBox = document.getElementById('overview-members');
      const membersList = document.getElementById('overview-members-list');
      membersList.replaceChildren();
      [['Ngành Đồng', 'Oanh Vũ', 'oanh-vu'], ['Ngành Thiếu', 'Ngành Thiếu', 'thieu'], ['Ngành Thanh', 'Ngành Thanh', 'thanh']]
        .forEach(([prefix, label, key]) => {
          const people = (data.members || []).filter((m) => m.branch.startsWith(prefix));
          if (!people.length) return;
          const group = el('section', 'overview-members-group');
          const head = el('h4', '');
          head.append(el('span', `overview-badge overview-badge-${key}`, String(people.length)), el('span', '', label));
          const ul = el('ul', 'overview-members-ul');
          people.forEach((m) => {
            const li = el('li', '');
            const btn = el('button', 'overview-member-btn');
            btn.type = 'button';
            btn.append(el('strong', '', m.name));
            const extra = [m.phapDanh, m.gender === 'nam' ? 'Nam' : m.gender === 'nu' ? 'Nữ' : '', m.age ? `${m.age} tuổi` : '']
              .filter(Boolean).join(' · ');
            if (extra) btn.append(el('span', '', extra));
            btn.addEventListener('click', () => showPersonProfile(m.id, { full: true }));
            li.append(btn);
            ul.append(li);
          });
          group.append(head, ul);
          membersList.append(group);
        });
      membersBox.hidden = !membersList.children.length;
      status.textContent = '';
      grid.hidden = false;
    } catch (error) {
      status.textContent = error.message;
    }
  }

  async function syncAuthState() {
    if (IS_FILE_PROTOCOL) return;
    try {
      const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
      const data = await res.json();
      const user = data.authenticated ? data.user : null;
      const isStaff = ['huynh_truong', 'admin'].includes(user?.role);
      const isPendingHT = user?.role === 'doan_sinh' && user?.requestedRole === 'huynh_truong';
      if (privatePage && (!user || ((page === 'tracking' || page === 'staff-announcements' || page === 'overview') && !isStaff) || (page === 'management' && user.role !== 'admin'))) {
        window.location.replace(homePath);
        return;
      }
      const inboxPage = document.getElementById('inbox-page');
      if (inboxPage) inboxPage.hidden = !(page === 'inbox' && Boolean(user));
      const contactPage = document.getElementById('contact-page');
      if (contactPage) contactPage.hidden = page !== 'contact';
      const overviewPage = document.getElementById('overview-page');
      if (overviewPage) overviewPage.hidden = !(page === 'overview' && isStaff);
      const overviewNavLink = document.getElementById('overview-nav-link');
      if (overviewNavLink) overviewNavLink.hidden = !isStaff;
      if (page === 'overview' && isStaff && signedInUser?.id !== user?.id) loadOverview();
      const trackingPage = document.getElementById('tracking-page');
      if (trackingPage) trackingPage.hidden = !(page === 'tracking' && isStaff);
      const staffAnnouncementsPage = document.getElementById('staff-announcements-page');
      if (staffAnnouncementsPage) staffAnnouncementsPage.hidden = !(page === 'staff-announcements' && isStaff);
      const identityChanged = signedInUser?.id !== user?.id;
      const roleChanged = signedInUser?.role !== user?.role;
      signedInUser = user;
      if (page === 'contact' && user && (identityChanged || roleChanged || !pageChat)) {
        if (pageChat) chatApps.delete(pageChat);
        pageChat = mountChatApp(document.getElementById('contact-letters-list'));
      }
      if (!page && (identityChanged || roleChanged) && monthEventsMap.size) updateSelectedDaySheet(selectedIsoDate);
      const settingsPage = document.getElementById('settings-page');
      if (settingsPage) settingsPage.hidden = !(page === 'settings' && user);
      if (page === 'settings' && user && identityChanged) loadSettingsPage();
      memberToolsLink.hidden = !['doan_sinh', 'huynh_truong', 'admin'].includes(user?.role);
      const myMessagesLink = document.getElementById('my-messages-link');
      if (myMessagesLink) myMessagesLink.hidden = user?.role !== 'doan_sinh';
      const contactNavLink = document.getElementById('contact-nav-link');
      if (contactNavLink) contactNavLink.hidden = !isStaff;
      if (trackingNavLink) trackingNavLink.hidden = !(isStaff || isPendingHT);
      if (staffToolsLink) staffToolsLink.hidden = !(isStaff || isPendingHT);
      managementLink.hidden = user?.role !== 'admin';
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
          const nameSpan = document.createElement('span');
          nameSpan.className = 'user-pill-name';
          nameSpan.textContent = shortName(user.fullName);
          headerUserName.replaceChildren(nameSpan);
          headerUserName.title = user.fullName;
        }
        if (user.role === 'admin') checkPendingHuynhTruong();
        refreshLetterUnread(user);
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
      location.href = '/';
    });
  }

  let googleToken = '';
  function updateGoogleSignup() {
    const google = Boolean(googleToken);
    document.getElementById('signup-phone').required = !google;
    document.getElementById('signup-phone-label').textContent = google ? 'Số điện thoại (nếu có)' : 'Số điện thoại *';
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
      const phone = document.getElementById('signup-phone').value.trim();
      const email = document.getElementById('signup-email').value.trim();
      if (!email && !googleToken) {
        showAuthAlert('Vui lòng nhập địa chỉ Gmail để đăng ký.');
        return;
      }
      const formData = new FormData(signupForm);
      const gender = formData.get('gender');
      if (!gender) {
        showAuthAlert('Vui lòng chọn giới tính Nam hoặc Nữ.');
        return;
      }
      const payload = {
        fullName: document.getElementById('signup-name').value.trim(),
        phapDanh: document.getElementById('signup-phapdanh').value.trim(),
        birthDate: document.getElementById('signup-birth').value,
        email,
        gender,
        requestedRole: formData.get('requestedRole'),
        googleToken,
        phone,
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
      googleToken = '';
      updateGoogleSignup();
      closeDialogEl(authDialog);
      await syncAuthState();
      location.href = '/';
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
    dateField.min = vietnamDate();
    const timeStart = document.getElementById('admin-cal-time-start');
    const timeEnd = document.getElementById('admin-cal-time-end');
    // Nội dung lịch mặc định viết hoa chữ cái đầu
    const capFirst = (text) => text.trim().replace(/\p{L}/u, (ch) => ch.toLocaleUpperCase('vi'));
    for (const field of [titleField, locationField, notesField]) {
      field.setAttribute('autocapitalize', 'sentences');
      field.addEventListener('blur', () => { field.value = capFirst(field.value); });
    }
    adminCalForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      for (const field of [titleField, locationField, notesField]) field.value = capFirst(field.value);
      const eventDate = dateField.value;
      const title = titleField.value.trim();
      if (eventDate < vietnamDate()) {
        adminCalMsg.textContent = 'Chỉ được thêm sự kiện từ hôm nay trở đi, không thể thêm vào quá khứ.';
        return;
      }
      if (!timeStart.value || !timeEnd.value || timeEnd.value <= timeStart.value) {
        adminCalMsg.textContent = 'Giờ kết thúc phải sau giờ bắt đầu.';
        return;
      }
      const attendanceChoice = adminCalForm.querySelector('input[name="hasAttendance"]:checked');
      if (!attendanceChoice) {
        adminCalMsg.textContent = 'Vui lòng chọn buổi này có điểm danh hay không.';
        return;
      }
      const hasAttendance = attendanceChoice.value === '1';
      const timeRange = `${timeStart.value} – ${timeEnd.value}`;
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
          body: JSON.stringify({ eventDate, title, timeRange, location, summary, hasAttendance }),
        });
        const data = await res.json();
        adminCalMsg.textContent = data.message || data.error || '';
        if (res.ok) {
          titleField.value = '';
          notesField.value = '';
          attendanceChoice.checked = false;
          document.dispatchEvent(new CustomEvent('gdpt:calendar-changed'));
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

  function canViewBranchDocs(user, branchSlug) {
    if (!user) return false;
    if (['admin', 'huynh_truong'].includes(user.role)) return true;
    const slug = String(branchSlug || '').toLowerCase();
    if (slug.includes('huynh')) return false;
    const targetLevel = slug.includes('thanh') ? 2 : slug.includes('thieu') ? 1 : slug.includes('dong') ? 0 : undefined;
    if (targetLevel === undefined) return false;
    const branch = String(user.branch || '');
    const userLevel = branch.startsWith('Ngành Thanh') ? 2 : branch.startsWith('Ngành Thiếu') ? 1 : 0;
    return userLevel >= targetLevel;
  }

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
        link.addEventListener('click', (event) => {
          if (!signedInUser) {
            event.preventDefault();
            document.querySelector('[data-open-auth="login"]')?.click();
            return;
          }
          if (!canViewBranchDocs(signedInUser, b.slug)) {
            event.preventDefault();
            alert('Bạn chưa đủ quyền xem tài liệu của ngành này.');
          }
        });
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
      img.src = b.slug === 'nganh-dong' || b.imagePath === 'assets/scene-oanhvu.svg'
        ? 'assets/nganh-dong.jpg'
        : b.slug === 'nganh-thieu' || b.imagePath === 'assets/scene-camp.svg'
          ? 'assets/nganh-thieu.jpg'
          : b.slug === 'nganh-thanh' || b.imagePath === 'assets/scene-phungsu.svg'
            ? 'assets/nganh-thanh.jpg'
            : b.slug === 'huynh-truong' || b.imagePath === 'assets/hero-courtyard.svg'
              ? 'assets/huynh-truong.jpg'
              : b.imagePath;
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
      if (!canViewBranchDocs(signedInUser, branch.slug)) {
        message.textContent = 'Bạn không có quyền xem tài liệu của ngành này.';
        return;
      }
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
      if ((event.id || event.autoKind) && ['huynh_truong', 'admin'].includes(signedInUser?.role)) {
        const deleteUrl = event.id
          ? `/api/admin/calendar?id=${event.id}`
          : `/api/admin/calendar/auto?date=${isoDate}&kind=${event.autoKind}`;
        const del = document.createElement('button');
        del.type = 'button';
        del.className = 'btn btn-secondary btn-sm btn-danger compact-detail-delete';
        del.textContent = 'Xóa sự kiện';
        del.addEventListener('click', async () => {
          if (!window.confirm(`Xóa sự kiện "${event.title}" khỏi lịch?`)) return;
          del.disabled = true;
          try {
            const res = await fetch(deleteUrl, { method: 'DELETE', credentials: 'same-origin' });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.error || 'Không thể xóa sự kiện.');
            renderedCalendar = '';
            await renderCalendarMonth(calYear, calMonth);
          } catch (error) {
            window.alert(error.message);
            del.disabled = false;
          }
        });
        item.querySelector('.compact-day-event').appendChild(del);
      }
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
    const hiddenAuto = new Set();
    if (!IS_FILE_PROTOCOL) {
      try {
        const res = await fetch(`/api/calendar?year=${year}&month=${month}`);
        if (!res.ok && renderedCalendar) return;
        if (res.ok) {
          const data = await res.json();
          (data.events || []).forEach((ev) => addCalendarEvent(nextEvents, ev.eventDate, ev));
          (data.hiddenAuto || []).forEach((h) => hiddenAuto.add(`${h.date}|${h.kind}`));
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
      if (date.getUTCDay() === 0 && !hiddenAuto.has(`${iso}|sunday`)
          && !nextEvents.get(iso)?.some((event) => event.category !== 'nghi-le')) {
        addCalendarEvent(nextEvents, iso, {
          autoKind: 'sunday',
          title: 'Sinh hoạt Chủ nhật GĐPT Giác Viên',
          timeRange: '13:30 – 16:30',
          location: 'Chùa Viên Giác',
          summary: 'Đón tiếp đoàn sinh Ngành Đồng, Thiếu, Thanh đến học Phật pháp và sinh hoạt tập thể.',
        });
      }
      const lunar = vietnamLunarDate(date);
      if ((lunar.day === 14 || lunar.day === 30) && !hiddenAuto.has(`${iso}|samhoi`)) {
        const monthLabel = `${lunar.month}${lunar.leap ? ' nhuận' : ''}`;
        addCalendarEvent(nextEvents, iso, {
          autoKind: 'samhoi',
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
    // Bấm ra vùng nền: hộp có ô nhập liệu thì không đóng (tránh mất chữ đang gõ);
    // hộp khác chỉ đóng khi cả lúc nhấn lẫn lúc thả chuột đều nằm ngoài khung.
    let pressedOnBackdrop = false;
    dialog.addEventListener('pointerdown', (event) => { pressedOnBackdrop = event.target === dialog; });
    dialog.addEventListener('click', (event) => {
      const hasInputs = dialog.querySelector('input:not([type="hidden"]), textarea, select');
      if (event.target === dialog && pressedOnBackdrop && !hasInputs) closeDialogEl(dialog);
      pressedOnBackdrop = false;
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

  /* Scroll-spy: cuộn tới mục nào thì mục đó trên menu có viền trên */
  if (!page) {
    const spyLinks = navLinks.filter((link) => (link.getAttribute('href') || '').startsWith('#'));
    const spyTargets = spyLinks
      .map((link) => ({ link, section: document.querySelector(link.getAttribute('href')) }))
      .filter((item) => item.section);
    let spyFrame = 0;
    const updateSpy = () => {
      spyFrame = 0;
      const header = document.querySelector('.site-header');
      const offset = (header ? header.offsetHeight : 0) + 80;
      let current = null;
      spyTargets.forEach((item) => {
        const rect = item.section.getBoundingClientRect();
        if (rect.top <= offset && rect.bottom > offset) current = item;
      });
      if (!current && window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) {
        current = spyTargets[spyTargets.length - 1] || null;
      }
      spyTargets.forEach((item) => item.link.classList.toggle('is-current', item === current));
    };
    window.addEventListener('scroll', () => {
      if (!spyFrame) spyFrame = requestAnimationFrame(updateSpy);
    }, { passive: true });
    window.addEventListener('resize', updateSpy);
    updateSpy();
  }

  syncAuthState();
  if (page === 'branches' || page === 'study-level') {
    document.getElementById(page === 'branches' ? 'cac-nganh' : 'resource-page').hidden = false;
    loadBranches();
  }
  if (page === 'youth') document.getElementById('thanh-nien').hidden = false;
  /* ==========================================================================
   * Ôn tập: 3 loại câu hỏi (trắc nghiệm, tự luận, điền khuyết)
   * ========================================================================== */
  const QUIZ_LETTERS = 'ABCDEF';
  const QUIZ_TYPE_LABELS = { mcq: 'Trắc nghiệm', essay: 'Tự luận', fill: 'Điền khuyết' };
  // So đáp án: không phân biệt hoa thường, có dấu hay không dấu, khoảng trắng thừa (giống server)
  const normalizeAnswer = (text) => String(text || '')
    .normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D')
    .toLowerCase().replace(/\s+/g, ' ').trim().replace(/[.!?,;:。]+$/, '').trim();
  const fmtTime = (sec) => `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;
  const branchLabelOf = (branch) => (branch === 'Chung' ? 'Kiến thức chung' : branch);
  const fetchJson = async (url, options = {}) => {
    const res = await fetch(url, { credentials: 'same-origin', ...options });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || 'Có lỗi xảy ra, vui lòng thử lại.');
    return data;
  };
  const makeDialog = () => {
    const dialog = document.createElement('dialog');
    dialog.className = 'modal-dialog quiz-dialog';
    const surface = el('div', 'dialog-surface');
    const header = el('div', 'dialog-header');
    const title = el('h3', '', '');
    const close = el('button', 'dialog-close', '✕');
    close.type = 'button';
    close.setAttribute('aria-label', 'Đóng');
    close.addEventListener('click', () => dialog.close());
    header.append(title, close);
    const body = el('div', 'quiz-dialog-body');
    surface.append(header, body);
    dialog.append(surface);
    // Bấm ra ngoài hộp thì đóng
    dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
    document.body.append(dialog);
    return { dialog, title, body };
  };

  if (page === 'review') {
    const reviewSection = document.getElementById('on-tap');
    const quizEl = document.getElementById('review-quiz');
    const scoreEl = document.getElementById('review-score');
    const tabBtns = Array.from(document.querySelectorAll('[data-review-branch]'));
    const setSelect = document.getElementById('review-set-select');
    const setsListEl = document.getElementById('review-sets-list');
    const fullscreenEl = document.getElementById('review-fullscreen');
    const fullscreenTitleEl = document.getElementById('review-fullscreen-title');
    const exitBtn = document.getElementById('review-exit');
    const timerEl = document.getElementById('review-timer');
    const progressBar = document.getElementById('review-progress-bar');
    const footerEl = document.getElementById('review-footer');
    const submitBtn = document.getElementById('review-submit');
    const resultEl = document.getElementById('review-result');
    const warningEl = document.getElementById('review-warning');
    let allQuestions = [];
    let timeLimits = {};
    let currentBranch = 'all';
    let currentSet = '';
    let myBest = {};
    let isStaff = false;
    let quiz = null;
    let timerId = null;
    let liveBoard = null; // { branch, setName, container, isVisible } — tự làm mới mỗi 10 giây

    const shuffle = (arr) => {
      const a = [...arr];
      for (let i = a.length - 1; i > 0; i -= 1) {
        const j = Math.floor(Math.random() * (i + 1));
        [a[i], a[j]] = [a[j], a[i]];
      }
      return a;
    };
    const setKey = (branch, setName) => `${branch}|${setName}`;
    const elapsed = () => (quiz ? Math.round((Date.now() - quiz.startedAt) / 1000) : 0);
    const stopTimer = () => {
      window.clearInterval(timerId);
      timerId = null;
    };

    const updateSetOptions = () => {};

    const updateProgress = () => {
      const total = quiz.items.length;
      const done = quiz.answers.size;
      scoreEl.textContent = `Đã trả lời ${done}/${total} câu`;
      progressBar.style.width = `${total ? (done / total) * 100 : 0}%`;
      submitBtn.textContent = done === total ? 'Nộp bài' : `Nộp bài (còn ${total - done} câu)`;
    };

    const tick = () => {
      if (!quiz) return;
      if (quiz.limit) {
        const left = Math.max(0, quiz.limit - elapsed());
        timerEl.textContent = `⏳ ${fmtTime(left)}`;
        timerEl.classList.toggle('is-low', left <= 60);
        if (left === 0) finishQuiz({ auto: true });
      } else {
        timerEl.textContent = `⏱ ${fmtTime(elapsed())}`;
      }
    };

    const renderQuestion = (item, qIdx) => {
      const card = el('div', 'quiz-card');
      card.append(el('span', 'quiz-badge', `${branchLabelOf(item.branch)} · ${QUIZ_TYPE_LABELS[item.type]}`),
        el('p', 'quiz-question', `Câu ${qIdx + 1}. ${item.q}`));
      if (item.type === 'mcq') {
        const opts = el('div', 'quiz-options');
        const feedback = el('p', 'quiz-feedback');
        const buttons = item.options.map((optText, oIdx) => {
          const btn = el('button', 'quiz-option');
          btn.type = 'button';
          btn.append(el('span', 'quiz-letter', QUIZ_LETTERS[oIdx]), el('span', '', optText));
          btn.addEventListener('click', () => {
            if (quiz.done || quiz.answers.has(qIdx)) return;
            const correct = oIdx === item.answer;
            quiz.answers.set(qIdx, { chosen: oIdx, correct });
            buttons.forEach((b) => { b.disabled = true; });
            btn.classList.add(correct ? 'is-correct' : 'is-wrong');
            if (!correct) buttons[item.answer].classList.add('is-correct');
            feedback.textContent = correct ? '✓ Chính xác!' : `✗ Chưa đúng. Đáp án đúng: ${QUIZ_LETTERS[item.answer]}. ${item.options[item.answer]}`;
            feedback.className = `quiz-feedback ${correct ? 'is-correct' : 'is-wrong'}`;
            updateProgress();
          });
          opts.appendChild(btn);
          return btn;
        });
        card.append(opts, feedback);
      } else {
        const field = item.type === 'essay' ? el('textarea', 'quiz-text-input') : el('input', 'quiz-text-input');
        if (item.type === 'essay') field.rows = 3;
        else field.type = 'text';
        field.maxLength = 2000;
        field.placeholder = item.type === 'essay' ? 'Viết câu trả lời của bạn…' : 'Điền từ còn thiếu vào chỗ ___';
        field.setAttribute('aria-label', `Câu trả lời câu ${qIdx + 1}`);
        field.autocomplete = 'off';
        field.spellcheck = false;
        field.addEventListener('input', () => {
          if (quiz.done) return;
          const text = field.value;
          if (text.trim()) quiz.answers.set(qIdx, { text, correct: normalizeAnswer(text) === normalizeAnswer(item.answerText) });
          else quiz.answers.delete(qIdx);
          updateProgress();
        });
        card.append(field);
      }
      return card;
    };

    const startQuiz = (setName, items, { practice = false } = {}) => {
      stopTimer();
      warningEl.hidden = true;
      // Trộn thứ tự câu hỏi và thứ tự đáp án mỗi lần làm
      quiz = {
        setName,
        branch: currentBranch,
        practice,
        done: false,
        leftCount: 0,
        startedAt: Date.now(),
        limit: practice ? 0 : (Number(timeLimits[setName]) || 0) * 60,
        answers: new Map(),
        items: shuffle(items).map((item) => {
          if (item.type !== 'mcq') return { ...item };
          const order = shuffle(item.options.map((_, i) => i));
          return { ...item, order, options: order.map((i) => item.options[i]), answer: order.indexOf(item.answer) };
        }),
      };
      fullscreenTitleEl.textContent = practice ? `${setName} · Làm lại câu sai` : setName;
      quizEl.replaceChildren(...quiz.items.map(renderQuestion));
      quizEl.hidden = false;
      footerEl.hidden = false;
      resultEl.hidden = true;
      resultEl.replaceChildren();
      liveBoard = null;
      updateProgress();
      tick();
      timerId = window.setInterval(tick, 1000);
      fullscreenEl.hidden = false;
      fullscreenEl.scrollTop = 0;
      document.body.style.overflow = 'hidden';
    };

    const openSetFullscreen = (setName) => {
      const list = allQuestions.filter((item) =>
        (currentBranch === 'all' || item.branch === currentBranch) && (item.setName || 'Đề 1') === setName);
      if (list.length) startQuiz(setName, list);
    };

    /* ---------- Bảng xếp hạng (tự cập nhật khi có người làm xong) ---------- */
    const renderBoard = (container, board, staff) => {
      if (!board.length) {
        container.replaceChildren(el('p', 'muted-note', 'Chưa có ai làm đề này.'));
        return;
      }
      const wrap = el('div', 'tracking-table-wrap');
      const table = el('table', 'tracking-table quiz-board');
      const head = el('tr');
      ['Hạng', 'Họ và tên', 'Điểm', 'Thời gian', ...(staff ? ['Số lần làm', 'Rời màn hình'] : [])]
        .forEach((c) => head.append(el('th', '', c)));
      const thead = el('thead');
      thead.append(head);
      const tbody = el('tbody');
      board.forEach((row) => {
        const tr = el('tr', row.isMe ? 'is-me' : '');
        const medal = ['🥇', '🥈', '🥉'][row.rank - 1] || String(row.rank);
        [medal, row.name, `${row.score}/${row.total}`, fmtTime(row.seconds),
          ...(staff ? [String(row.attempts), row.leftCount ? `${row.leftCount} lần` : '—'] : [])]
          .forEach((v) => tr.append(el('td', '', v)));
        tbody.append(tr);
      });
      table.append(thead, tbody);
      wrap.append(table);
      container.replaceChildren(wrap);
    };

    const loadBoard = async (branch, setName, container, quiet = false) => {
      if (!quiet) container.replaceChildren(el('p', 'muted-note', 'Đang tải bảng xếp hạng…'));
      try {
        const data = await fetchJson(`/api/reviews/results?${new URLSearchParams({ branch, set: setName })}`);
        renderBoard(container, data.board || [], data.staff);
      } catch {
        if (!quiet) container.replaceChildren(el('p', 'muted-note', 'Không tải được bảng xếp hạng.'));
      }
    };
    const watchBoard = (branch, setName, container, isVisible) => {
      liveBoard = { branch, setName, container, isVisible };
      loadBoard(branch, setName, container);
    };
    window.setInterval(() => {
      if (liveBoard && !document.hidden && liveBoard.isVisible()) {
        loadBoard(liveBoard.branch, liveBoard.setName, liveBoard.container, true);
      }
    }, 10000);

    /* ---------- Nộp bài và kết quả ---------- */
    const finishQuiz = async ({ auto = false } = {}) => {
      if (!quiz || quiz.done) return;
      const total = quiz.items.length;
      const unanswered = total - quiz.answers.size;
      if (!auto && unanswered && !window.confirm(`Bạn còn ${unanswered} câu chưa trả lời. Câu chưa trả lời sẽ tính là sai. Vẫn nộp bài?`)) return;
      quiz.done = true;
      stopTimer();
      warningEl.hidden = true;
      const current = quiz;
      const seconds = current.limit ? Math.min(elapsed(), current.limit) : elapsed();
      const graded = new Map(current.items.map((item, i) => [item.id, Boolean(current.answers.get(i)?.correct)]));
      let saveNote = '';
      if (!current.practice) {
        const answers = current.items.map((item, i) => {
          const a = current.answers.get(i);
          return item.type === 'mcq'
            ? { id: item.id, choice: a ? item.order[a.chosen] : null }
            : { id: item.id, text: a?.text || '' };
        });
        try {
          const data = await fetchJson('/api/reviews/result', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ branch: current.branch, setName: current.setName, answers, seconds, leftCount: current.leftCount }),
          });
          (data.graded || []).forEach((g) => graded.set(g.id, g.correct));
        } catch (error) {
          saveNote = `Chưa lưu được điểm: ${error.message}`;
        }
      }
      const score = [...graded.values()].filter(Boolean).length;
      const wrongItems = current.items.filter((item) => !graded.get(item.id));
      const percent = Math.round((score / total) * 100);
      const stars = percent >= 90 ? 3 : percent >= 70 ? 2 : percent >= 50 ? 1 : 0;
      quizEl.hidden = true;
      footerEl.hidden = true;
      progressBar.style.width = '100%';
      scoreEl.textContent = '';
      timerEl.classList.remove('is-low');
      const summary = el('div', 'quiz-summary');
      summary.append(
        el('p', 'quiz-stars', '★'.repeat(stars) + '☆'.repeat(3 - stars)),
        el('p', 'quiz-big-score', `${score}/${total}`),
        el('p', 'quiz-summary-text', [
          `Đúng ${percent}%`, `Thời gian ${fmtTime(seconds)}`,
          current.leftCount ? `Rời màn hình ${current.leftCount} lần` : '',
        ].filter(Boolean).join(' · ')),
        el('p', 'quiz-cheer', auto ? 'Đã hết giờ làm bài, bài của bạn đã được nộp.'
          : percent === 100 ? 'Tuyệt vời! Bạn trả lời đúng hết.'
            : percent >= 70 ? 'Làm tốt lắm! Cố gắng thêm chút nữa nhé.' : 'Không sao, ôn lại rồi làm lần nữa nhé!'),
      );
      if (saveNote) summary.append(el('p', 'quiz-save-error', saveNote));
      const actions = el('div', 'quiz-result-actions');
      if (wrongItems.length) {
        const retryWrong = el('button', 'btn btn-primary', `Làm lại ${wrongItems.length} câu sai`);
        retryWrong.type = 'button';
        const originals = wrongItems.map((w) => allQuestions.find((q) => q.id === w.id)).filter(Boolean);
        retryWrong.addEventListener('click', () => startQuiz(current.setName, originals, { practice: true }));
        actions.append(retryWrong);
      }
      const retryAll = el('button', 'btn btn-secondary', 'Làm lại cả đề');
      retryAll.type = 'button';
      retryAll.addEventListener('click', () => openSetFullscreen(current.setName));
      actions.append(retryAll);
      resultEl.replaceChildren(summary, actions);
      if (wrongItems.length) {
        const review = el('div', 'quiz-wrong-list');
        review.append(el('h3', '', 'Xem lại câu sai'));
        wrongItems.forEach((item) => {
          const a = current.answers.get(current.items.indexOf(item));
          const card = el('div', 'quiz-wrong-item');
          const yours = item.type === 'mcq'
            ? (a ? `Bạn chọn: ${item.options[a.chosen]}` : 'Bạn chưa trả lời')
            : (a ? `Bạn trả lời: ${a.text.trim()}` : 'Bạn chưa trả lời');
          const right = item.type === 'mcq' ? item.options[item.answer] : item.answerText;
          card.append(el('p', 'quiz-question', item.q), el('p', 'quiz-wrong-chosen', yours),
            el('p', 'quiz-wrong-right', `Đáp án đúng: ${right}`));
          review.append(card);
        });
        resultEl.append(review);
      }
      const boardBox = el('div', 'quiz-board-box');
      const boardList = el('div');
      boardBox.append(el('h3', '', '🏆 Bảng xếp hạng'), boardList);
      resultEl.append(boardBox);
      resultEl.hidden = false;
      fullscreenEl.scrollTop = 0;
      watchBoard(current.branch, current.setName, boardList, () => !fullscreenEl.hidden && !resultEl.hidden);
      if (!current.practice) loadMyBest().then(renderReviewQuiz);
    };
    submitBtn.addEventListener('click', () => finishQuiz());

    // Cảnh báo khi rời màn hình làm bài (chuyển app, chuyển tab, cửa sổ khác che lên)
    const onLeave = () => {
      if (!quiz || quiz.done || fullscreenEl.hidden || !warningEl.hidden) return;
      quiz.leftCount += 1;
      warningEl.hidden = false;
    };
    document.addEventListener('visibilitychange', () => { if (document.hidden) onLeave(); });
    window.addEventListener('blur', onLeave);
    document.getElementById('review-warning-ok').addEventListener('click', () => { warningEl.hidden = true; });

    const loadMyBest = async () => {
      try {
        myBest = (await fetchJson('/api/reviews/results')).mine || {};
      } catch { /* bỏ qua */ }
    };

    /* ---------- Huynh trưởng duyệt lại câu tự luận / điền khuyết ---------- */
    const boardBox = makeDialog();
    const gradeBox = makeDialog();
    const loadAttempts = async (branch, setName) => {
      gradeBox.body.replaceChildren(el('p', 'muted-note', 'Đang tải bài làm…'));
      let data;
      try {
        data = await fetchJson(`/api/reviews/attempts?${new URLSearchParams({ branch, set: setName })}`);
      } catch (error) {
        gradeBox.body.replaceChildren(el('p', 'muted-note', error.message));
        return;
      }
      if (!data.attempts.length) {
        gradeBox.body.replaceChildren(el('p', 'muted-note', 'Chưa có bài làm nào có câu tự luận hoặc điền khuyết.'));
        return;
      }
      gradeBox.body.replaceChildren();
      data.attempts.forEach((attempt) => {
        const box = el('div', 'grade-attempt');
        const scoreText = el('span', 'grade-score', `${attempt.score}/${attempt.total}`);
        const head = el('div', 'grade-head');
        const when = attempt.createdAt.replace('T', ' ').slice(0, 16).split(' ');
        const [y, m, d] = when[0].split('-');
        head.append(el('strong', '', attempt.name), el('span', 'muted-note', `${d}/${m}/${y} ${when[1] || ''}`), scoreText);
        box.append(head);
        attempt.items.forEach((item) => {
          const row = el('div', 'grade-item');
          row.append(el('p', 'grade-q', `${QUIZ_TYPE_LABELS[item.type]} · ${item.q}`),
            el('p', 'grade-given', `Trả lời: ${item.given.trim() || '(bỏ trống)'}`),
            el('p', 'grade-key', `Đáp án đúng: ${item.answerText}`));
          const btns = el('div', 'grade-buttons');
          const mk = (label, value) => {
            const b = el('button', `btn btn-sm ${item.correct === value ? (value ? 'grade-on-right' : 'grade-on-wrong') : 'btn-secondary'}`, label);
            b.type = 'button';
            b.addEventListener('click', async () => {
              if (item.correct === value) return;
              b.disabled = true;
              try {
                const res = await fetchJson('/api/reviews/grade', {
                  method: 'POST', headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({ resultId: attempt.id, questionId: item.id, correct: value }),
                });
                item.correct = value;
                item.reviewed = true;
                scoreText.textContent = `${res.score}/${res.total}`;
                btns.replaceChildren(mk('✓ Đúng', true), mk('✗ Sai', false), el('span', 'grade-reviewed', 'Đã duyệt'));
              } catch (error) {
                window.alert(error.message);
                b.disabled = false;
              }
            });
            return b;
          };
          btns.append(mk('✓ Đúng', true), mk('✗ Sai', false));
          if (item.reviewed) btns.append(el('span', 'grade-reviewed', 'Đã duyệt'));
          row.append(btns);
          box.append(row);
        });
        gradeBox.body.append(box);
      });
    };

    const renderReviewQuiz = () => {
      const filtered = allQuestions.filter((item) =>
        (currentBranch === 'all' || item.branch === currentBranch)
        && (!currentSet || normalizeAnswer(item.setName || 'Đề 1').includes(currentSet)));
      setsListEl.replaceChildren();
      if (!filtered.length) {
        setsListEl.textContent = currentSet ? 'Không tìm thấy đề phù hợp.' : 'Chưa có bộ đề nào trong mục này.';
        return;
      }
      const sets = new Map();
      filtered.forEach((item) => {
        const name = item.setName || 'Đề 1';
        const info = sets.get(name) || { count: 0, text: 0 };
        info.count += 1;
        if (item.type !== 'mcq') info.text += 1;
        sets.set(name, info);
      });
      sets.forEach((info, setName) => {
        const row = el('div', 'quiz-set-row');
        const btn = el('button', 'quiz-set-open');
        btn.type = 'button';
        const meta = el('span', 'quiz-set-info');
        const limit = Number(timeLimits[setName]) || 0;
        meta.append(el('strong', '', setName),
          el('small', '', `${info.count} câu hỏi · ${limit ? `${limit} phút` : 'Không giới hạn thời gian'}`));
        const best = myBest[setKey(currentBranch, setName)];
        if (best) meta.append(el('small', 'quiz-set-best', `Điểm cao nhất của bạn: ${best.score}/${best.total} · ${fmtTime(best.seconds)}`));
        btn.append(meta, el('span', 'quiz-set-go', 'Làm bài →'));
        btn.addEventListener('click', () => {
          if (limit && !window.confirm(`Đề này làm trong ${limit} phút. Hết giờ bài sẽ tự nộp. Bắt đầu làm bài?`)) return;
          openSetFullscreen(setName);
        });
        const side = el('div', 'quiz-set-side');
        const branch = currentBranch;
        const rank = el('button', 'btn btn-secondary btn-sm', '🏆 Xếp hạng');
        rank.type = 'button';
        rank.addEventListener('click', () => {
          boardBox.title.textContent = `Bảng xếp hạng · ${setName}`;
          boardBox.dialog.showModal();
          watchBoard(branch, setName, boardBox.body, () => boardBox.dialog.open);
        });
        side.append(rank);
        if (isStaff && info.text) {
          const grade = el('button', 'btn btn-secondary btn-sm', '📝 Duyệt bài');
          grade.type = 'button';
          grade.addEventListener('click', () => {
            gradeBox.title.textContent = `Duyệt bài · ${setName}`;
            gradeBox.dialog.showModal();
            loadAttempts(branch, setName);
          });
          side.append(grade);
        }
        row.append(btn, side);
        setsListEl.appendChild(row);
      });
    };

    exitBtn.addEventListener('click', () => {
      if (quiz && !quiz.done && quiz.answers.size && !window.confirm('Thoát bây giờ thì bài làm sẽ không được lưu. Vẫn thoát?')) return;
      stopTimer();
      quiz = null;
      liveBoard = null;
      warningEl.hidden = true;
      timerEl.classList.remove('is-low');
      fullscreenEl.hidden = true;
      document.body.style.overflow = '';
    });

    const loadReviews = async () => {
      try {
        const data = await fetchJson('/api/reviews');
        allQuestions = data.reviews || [];
        timeLimits = data.timeLimits || {};
        await loadMyBest();
        updateSetOptions();
        renderReviewQuiz();
      } catch {
        setsListEl.textContent = 'Vui lòng đăng nhập để xem bài ôn tập.';
      }
    };

    tabBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        currentBranch = btn.dataset.reviewBranch || 'all';
        tabBtns.forEach((b) => {
          b.className = b === btn ? 'btn btn-primary btn-sm' : 'btn btn-secondary btn-sm';
        });
        updateSetOptions();
        renderReviewQuiz();
      });
    });
    setSelect.addEventListener('input', () => {
      currentSet = normalizeAnswer(setSelect.value);
      renderReviewQuiz();
    });

    syncAuthState().then(() => {
      isStaff = ['huynh_truong', 'admin'].includes(signedInUser?.role);
      document.getElementById('review-create-link').hidden = !isStaff;
      if (!isStaff && signedInUser) {
        // Đoàn sinh chỉ thấy đề của ngành mình, không có các nút chọn ngành
        currentBranch = signedInUser.branch;
        document.getElementById('review-branch-tabs').style.display = 'none';
      }
      loadReviews();
    });
    reviewSection.hidden = false;
  }

  /* ---------- Trang Tạo câu hỏi (Huynh trưởng / Admin) ---------- */
  if (page === 'review-create') {
    const section = document.getElementById('review-create-page');
    const branchField = document.getElementById('qc-branch');
    const setField = document.getElementById('qc-set');
    const timeField = document.getElementById('qc-time');
    const setNote = document.getElementById('qc-set-note');
    const setList = document.getElementById('qc-set-list');
    const form = document.getElementById('qc-form');
    const status = document.getElementById('qc-status');
    const typeBtns = [...document.querySelectorAll('[data-qtype]')];
    let qtype = 'mcq';
    let questions = [];
    let limits = {};

    const refreshSetInfo = () => {
      const name = setField.value.trim();
      const count = questions.filter((q) => q.setName === name).length;
      if (name in limits) timeField.value = String(limits[name]);
      setNote.textContent = count
        ? `Bộ đề "${name}" đang có ${count} câu. Câu mới sẽ được thêm vào bộ đề này.`
        : name ? `Bộ đề "${name}" chưa có câu nào, sẽ được tạo mới.` : '';
    };
    const loadSets = async () => {
      try {
        const data = await fetchJson('/api/reviews');
        questions = data.reviews || [];
        limits = data.timeLimits || {};
        setList.replaceChildren(...[...new Set(questions.map((q) => q.setName))].map((s) => new Option(s)));
        refreshSetInfo();
      } catch { /* bỏ qua */ }
    };
    setField.addEventListener('input', refreshSetInfo);

    const applyType = () => {
      typeBtns.forEach((b) => {
        const on = b.dataset.qtype === qtype;
        b.classList.toggle('is-active', on);
        b.setAttribute('aria-selected', String(on));
      });
      document.getElementById('qc-options').hidden = qtype !== 'mcq';
      document.getElementById('qc-answer-mcq').hidden = qtype !== 'mcq';
      document.getElementById('qc-answer-text').hidden = qtype === 'mcq';
      document.getElementById('qc-blank').hidden = qtype === 'mcq';
      form.querySelector('.qc-fill-hint').hidden = qtype !== 'fill';
      form.elements.question.placeholder = qtype === 'fill' ? 'Ví dụ: Châm ngôn Ngành Oanh là Hòa ___ Vui' : 'Nhập câu hỏi…';
      status.textContent = '';
    };
    typeBtns.forEach((b) => b.addEventListener('click', () => { qtype = b.dataset.qtype; applyType(); }));

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const question = form.elements.question.value.trim();
      const options = ['opt0', 'opt1', 'opt2', 'opt3'].map((k) => form.elements[k].value.trim());
      const answerIndex = Number(form.elements.answerIndex.value);
      const answerText = form.elements.answerText.value.trim();
      const setName = setField.value.trim();
      let error = '';
      if (!setName) error = 'Vui lòng nhập tên bộ đề.';
      else if (!question) error = 'Vui lòng nhập câu hỏi.';
      else if (qtype === 'mcq' && (!options[0] || !options[1])) error = 'Câu trắc nghiệm cần ít nhất đáp án A và B.';
      else if (qtype === 'mcq' && !options[answerIndex]) error = `Đáp án ${QUIZ_LETTERS[answerIndex]} đang để trống.`;
      else if (qtype === 'fill' && !question.includes('___')) error = 'Câu điền khuyết cần có chỗ trống ___ (3 dấu gạch dưới).';
      else if (qtype !== 'mcq' && !answerText) error = 'Vui lòng nhập câu trả lời đúng.';
      if (error) {
        status.textContent = error;
        status.classList.add('is-error');
        return;
      }
      // Bỏ đáp án trống ở giữa, giữ đúng vị trí đáp án đúng
      const kept = options.map((o, i) => [o, i]).filter(([o]) => o);
      const submit = form.querySelector('button[type="submit"]');
      submit.disabled = true;
      try {
        const data = await fetchJson('/api/reviews', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            type: qtype, branch: branchField.value, setName, question, answerText,
            options: qtype === 'mcq' ? kept.map(([o]) => o) : [],
            answerIndex: qtype === 'mcq' ? kept.findIndex(([, i]) => i === answerIndex) : -1,
            timeLimit: Number(timeField.value),
          }),
        });
        status.textContent = `${data.message} (${QUIZ_TYPE_LABELS[qtype]} · ${setName})`;
        status.classList.remove('is-error');
        form.reset();
        applyType();
        status.textContent = `${data.message} (${QUIZ_TYPE_LABELS[qtype]} · ${setName})`;
        form.elements.question.focus();
        await loadSets();
      } catch (err) {
        status.textContent = err.message;
        status.classList.add('is-error');
      } finally {
        submit.disabled = false;
      }
    });

    /* Nhập đề từ file Word: dùng ngành, bộ đề, thời gian đã chọn ở trên */
    const importForm = document.getElementById('review-import-form');
    const importStatus = document.getElementById('review-import-status');
    const importErrors = document.getElementById('review-import-errors');
    const importPreview = document.getElementById('review-import-preview');
    const importSave = document.getElementById('review-import-save');
    const sendImport = async (preview) => {
      const file = importForm.elements.file.files[0];
      if (!file || !file.size) throw new Error('Vui lòng chọn file Word (.docx).');
      if (!/\.docx$/i.test(file.name)) throw new Error('Chỉ nhận file Word dạng .docx (Word 2007 trở lên). File .doc cũ hãy mở bằng Word rồi Lưu thành .docx.');
      if (file.size > 5 * 1024 * 1024) throw new Error('File phải nhỏ hơn 5 MB.');
      if (!setField.value.trim()) throw new Error('Vui lòng nhập tên bộ đề ở trên.');
      const res = await fetch(`/api/reviews/import${preview ? '?preview=1' : ''}`, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/octet-stream',
          'X-Review-Branch': encodeURIComponent(branchField.value),
          'X-Review-Set': encodeURIComponent(setField.value.trim()),
          'X-Review-Time': encodeURIComponent(timeField.value),
        },
        body: file,
      });
      const data = await res.json().catch(() => ({}));
      return { ok: res.ok, data };
    };
    const resetImport = () => {
      importErrors.hidden = true;
      importPreview.hidden = true;
      importSave.hidden = true;
      importErrors.replaceChildren();
      importPreview.replaceChildren();
    };
    importForm.addEventListener('change', resetImport);
    importForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      resetImport();
      importStatus.textContent = 'Đang đọc file…';
      try {
        const { ok, data } = await sendImport(true);
        (data.errors || []).forEach((msg) => importErrors.append(el('li', '', msg)));
        importErrors.hidden = !(data.errors || []).length;
        if (!ok) {
          importStatus.textContent = data.error || 'Không đọc được file.';
          return;
        }
        data.questions.forEach((q) => {
          const li = el('li');
          li.append(el('strong', '', `[${QUIZ_TYPE_LABELS[q.type]}] ${q.q}`));
          const ul = el('ul');
          if (q.type === 'mcq') {
            q.options.forEach((o, i) => ul.append(el('li', i === q.answer ? 'is-answer' : '', `${QUIZ_LETTERS[i]}. ${o}${i === q.answer ? '  ✓' : ''}`)));
          } else {
            ul.append(el('li', 'is-answer', `Câu trả lời đúng: ${q.answerText}`));
          }
          li.append(ul);
          importPreview.append(li);
        });
        importPreview.hidden = false;
        importSave.hidden = false;
        importSave.textContent = `Lưu ${data.questions.length} câu vào bộ đề`;
        importStatus.textContent = `Đọc được ${data.questions.length} câu hỏi${data.errors?.length ? `, bỏ qua ${data.errors.length} câu lỗi (xem bên dưới)` : ''}. Kiểm tra lại rồi bấm Lưu.`;
      } catch (error) {
        importStatus.textContent = error.message || 'Không đọc được file.';
      }
    });
    importSave.addEventListener('click', async () => {
      importSave.disabled = true;
      importStatus.textContent = 'Đang lưu…';
      try {
        const { ok, data } = await sendImport(false);
        importStatus.textContent = data.message || data.error || '';
        if (ok) {
          resetImport();
          importForm.elements.file.value = '';
          await loadSets();
        }
      } catch (error) {
        importStatus.textContent = error.message;
      } finally {
        importSave.disabled = false;
      }
    });

    syncAuthState().then(() => {
      if (!['huynh_truong', 'admin'].includes(signedInUser?.role)) {
        window.location.replace('?trang=on-tap');
        return;
      }
      applyType();
      loadSets();
      section.hidden = false;
    });
  }
  if (page === 'youth-activity') {
    const back = document.getElementById('resource-back');
    back.href = '?trang=hoat-dong-thanh-nien';
    back.textContent = '← Hoạt động thanh niên';
    const activitySlug = pageParams.get('hoat-dong');
    const activity = Array.from(document.querySelectorAll('.youth-activities a')).find((link) =>
      new URL(link.href).searchParams.get('hoat-dong') === activitySlug);
    if (activitySlug === 'morse') {
      renderResource(activity?.textContent || 'Morse', 'Bảng mã tín hiệu Morse:');
      const img = document.createElement('img');
      img.src = 'assets/morse-chart.jpg';
      img.alt = 'Bảng mã tín hiệu Morse';
      img.style.maxWidth = '100%';
      img.style.height = 'auto';
      img.style.marginTop = '12px';
      img.style.borderRadius = '8px';
      document.getElementById('resource-message')?.appendChild(img);
    } else {
      renderResource(activity?.textContent || 'Hoạt động thanh niên',
        activity ? 'Tài liệu sẽ được bổ sung.' : 'Không tìm thấy hoạt động này.');
    }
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
