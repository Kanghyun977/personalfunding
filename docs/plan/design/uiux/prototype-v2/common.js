/* 게시용 덧붙임: 보기 창에서 저장 공간을 쓸 수 없을 때 window.name에 담아 화면 사이 상태를 이어 줌 */
(function () {
  function mk(ns) {
    function load() { try { var o = JSON.parse(window.name || '{}'); return (o && typeof o === 'object') ? o : {}; } catch (e) { return {}; } }
    function save(o) { try { window.name = JSON.stringify(o); } catch (e) {} }
    return {
      getItem: function (k) { var o = load(); return (o[ns] && k in o[ns]) ? o[ns][k] : null; },
      setItem: function (k, v) { var o = load(); o[ns] = o[ns] || {}; o[ns][k] = String(v); save(o); },
      removeItem: function (k) { var o = load(); if (o[ns]) delete o[ns][k]; save(o); },
      clear: function () { var o = load(); delete o[ns]; save(o); }
    };
  }
  ['localStorage', 'sessionStorage'].forEach(function (n) {
    try { var s = window[n]; s.setItem('__t', '1'); s.removeItem('__t'); }
    catch (e) { try { Object.defineProperty(window, n, { value: mk(n), configurable: true }); } catch (_) {} }
  });
})();
/* 생일 선물 펀딩(가칭) 프로토타입 공통 스크립트
   - 샘플 데이터, 화면 간 상태(localStorage), 공통 부품(Web Components), 창 · 알림 도우미
   - 외부 라이브러리 없음. file:// 로 열어도 동작 */
(function () {
  'use strict';

  /* ---------- 설정 ---------- */
  var CONFIG = {
    serviceName: '생일 선물 펀딩(가칭)',
    helpMail: 'help@(주소 미정)',
    minTarget: 50000,
    maxTarget: 1000000,
    maxPeople: 50,
    correctionDays: 7,
    showAgeCheck: false // 만 14세 확인(★): 기획 담당자 승인 전이라 숨김
  };

  var PAGES = {
    p00: '00-로그인.html',
    p01: '01-시작하기.html',
    p02: '02-갖고싶은선물올리기.html',
    p03: '03-목표금액정하기.html',
    p04: '04-함께할인원(한사람몫보기).html',
    p05: '05-받을곳연결(송금앱링크).html',
    p06: '06-계좌번호등록.html',
    p07: '07-모자랄때남을때정하기.html',
    p08: '08-생일날짜마감시각.html',
    p09: '09-마지막확인과펀딩열기.html',
    p10: '10-초대알리기.html',
    p11: '11-내펀딩.html',
    p12: '12-통장과맞춰보기(정정).html',
    p13: '13-마무리.html',
    p14: '14-마무리카드만들기.html',
    p15: '15-초대보기.html',
    p16: '16-보탤금액정하기.html',
    p17: '17-보내기전확인.html',
    p18: '18-보냈어요알리기.html',
    p19: '19-고마워요.html',
    p20: '20-상태안내.html'
  };

  var TEXT = {
    shortRules: {
      fill: '남은 금액은 내가 채워서 원래 선물을 살게요',
      swap: '모인 만큼에 맞는 다른 선물로 바꾸고 마무리 카드에 알릴게요'
    },
    overRules: {
      use: '선물에 같이 쓸게요 (옵션 · 배송비 등)',
      ret: '남은 돈은 내가 친구들에게 직접 돌려줄게요'
    },
    shortShort: { fill: '모자라면: 내가 채워요', swap: '모자라면: 모인 만큼에 맞는 선물로 바꿔요' },
    overShort: { use: '남으면: 선물에 같이 써요', ret: '남으면: 내가 직접 돌려줘요' },
    inviteMsgs: [
      '내 생일에 이거 갖고 싶어. 보태 줄 수 있는 만큼만 같이 채워 줄래?',
      '올해 생일 위시는 이거 하나! 같이 채워 주면 정말 기쁠 것 같아',
      '생일 선물 고민하지 마! 갖고 싶은 걸 골라 뒀어'
    ],
    closingMsgs: [
      '덕분에 갖고 싶던 선물을 받았어! 정말 고마워',
      '보태 준 마음 하나하나 잘 받았어. 고마워!',
      '너희 덕분에 최고의 생일이었어!'
    ],
    banks: ['KB국민은행', '신한은행', '우리은행', '하나은행', 'NH농협은행', 'IBK기업은행', '카카오뱅크', '토스뱅크', '케이뱅크', '새마을금고', '우체국']
  };

  /* ---------- 날짜 ---------- */
  var DAY = ['일', '월', '화', '수', '목', '금', '토'];
  function today0() { var d = new Date(); d.setHours(0, 0, 0, 0); return d; }
  function addDays(d, n) { var x = new Date(d); x.setDate(x.getDate() + n); return x; }
  function toISO(d) {
    var m = d.getMonth() + 1, dd = d.getDate();
    return d.getFullYear() + '-' + (m < 10 ? '0' : '') + m + '-' + (dd < 10 ? '0' : '') + dd;
  }
  function fromISO(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function fmtDate(s) { var d = fromISO(s); return (d.getMonth() + 1) + '월 ' + d.getDate() + '일'; }
  function fmtDateDay(s) { var d = fromISO(s); return fmtDate(s) + ' (' + DAY[d.getDay()] + ')'; }
  function fmtNight(s) { return fmtDate(s) + ' 밤'; }
  function daysLeft(s) { return Math.round((fromISO(s) - today0()) / 86400000); }

  /* ---------- 숫자 ---------- */
  function won(n) { return Number(n || 0).toLocaleString('ko-KR') + '원'; }
  function manWon(n) {
    n = Math.round(n);
    var man = Math.floor(n / 10000), rest = n % 10000, out = '';
    if (man) out += man + '만';
    if (rest) {
      var chun = Math.floor(rest / 1000), r2 = rest % 1000;
      if (chun) out += (out ? ' ' : '') + chun + '천';
      if (r2) out += (out ? ' ' : '') + r2;
    }
    return (out || '0') + ' 원';
  }
  function parseMoney(s) { var v = String(s || '').replace(/[^0-9]/g, ''); return v ? parseInt(v, 10) : 0; }
  function bindMoneyInput(input, onChange) {
    input.addEventListener('input', function () {
      var v = parseMoney(input.value);
      input.value = v ? v.toLocaleString('ko-KR') : '';
      if (onChange) onChange(v);
    });
  }

  /* ---------- 상태 저장 ---------- */
  var KEY = 'bdf_proto_state_v1';
  function blank() {
    return {
      login: false,
      nickname: '서진',
      draft: { giftName: '', price: 0, photo: '', mall: '', target: 0, people: 8, recvType: 'link',
        link: '', linkOpened: false, linkConfirmed: false, bank: '', account: '', holder: '',
        shortRule: '', overRule: '', birthday: '', deadline: '' },
      funding: null,
      flags: { openedThisYear: false },
      friend: { amount: 0, nick: '', reported: false, pendingReturn: false, prevPercent: 0 }
    };
  }
  var Store = {
    get: function () {
      try { var s = JSON.parse(localStorage.getItem(KEY)); if (s) return s; } catch (e) { /* 새로 만듦 */ }
      return blank();
    },
    set: function (s) { localStorage.setItem(KEY, JSON.stringify(s)); },
    update: function (fn) { var s = Store.get(); fn(s); Store.set(s); return s; },
    reset: function () { localStorage.removeItem(KEY); localStorage.removeItem('bdf_page_data'); }
  };

  /* 화면 전환 + 데이터 전달 (가이드 공통 기능) */
  function navigateTo(file, data) {
    if (data !== undefined) localStorage.setItem('bdf_page_data', JSON.stringify(data));
    location.href = file;
  }
  function getPageData() { try { return JSON.parse(localStorage.getItem('bdf_page_data')); } catch (e) { return null; } }
  function clearPageData() { localStorage.removeItem('bdf_page_data'); }
  function saveFormData(formId) {
    var f = document.getElementById(formId); if (!f) return;
    var o = {}; Array.prototype.forEach.call(f.elements, function (el) {
      if (!el.name) return;
      if (el.type === 'radio') { if (el.checked) o[el.name] = el.value; }
      else if (el.type === 'checkbox') o[el.name] = el.checked;
      else o[el.name] = el.value;
    });
    localStorage.setItem('bdf_form_' + formId, JSON.stringify(o));
  }
  function restoreFormData(formId) {
    var f = document.getElementById(formId); if (!f) return;
    var o; try { o = JSON.parse(localStorage.getItem('bdf_form_' + formId)); } catch (e) { o = null; }
    if (!o) return;
    Array.prototype.forEach.call(f.elements, function (el) {
      if (!el.name || !(el.name in o)) return;
      if (el.type === 'radio') el.checked = (o[el.name] === el.value);
      else if (el.type === 'checkbox') el.checked = !!o[el.name];
      else el.value = o[el.name];
    });
  }

  /* ---------- 펀딩 계산 ---------- */
  function activeReports(f) { return (f.reports || []).filter(function (r) { return !r.excluded; }); }
  function total(f) { return activeReports(f).reduce(function (a, r) { return a + r.amount; }, 0); }
  function percent(f) { return f.target ? Math.round(total(f) / f.target * 100) : 0; }
  function cheerCount(f) { return activeReports(f).length; }
  function isEnded(f) { return f.status === 'full' || f.status === 'closed'; }
  function correctionUntil(f) { return toISO(addDays(fromISO(f.endedAt || toISO(today0())), CONFIG.correctionDays)); }
  function resultRule(f) {
    return total(f) < f.target ? TEXT.shortShort[f.shortRule] : TEXT.overShort[f.overRule];
  }
  function recommend(f) {
    var base = f.target / f.people;
    var vals = [base / 4, base / 2, base].map(function (v) {
      var r = Math.round(v / 10000) * 10000;
      if (r < 10000) r = 10000;
      if (r > f.target) r = f.target;
      return r;
    });
    return vals.filter(function (v, i) { return vals.indexOf(v) === i; });
  }
  function portion(target, people) { return Math.round(target / people / 1000) * 1000; }

  /* ---------- 샘플 데이터 (유저스토리 시나리오 기준, 가상의 이름) ---------- */
  function sampleFunding(kind) {
    var t = today0();
    var f = {
      giftName: '무선 이어폰 프로', price: 300000, photo: 'images/img-sample-earphone.png',
      mall: 'https://shop.example.com/earphone-pro', target: 300000, people: 8,
      recvType: 'link', link: 'https://pay.example.com/to/seojin', bank: '', account: '', holder: '',
      shortRule: 'fill', overRule: 'use',
      birthday: toISO(addDays(t, 11)), deadline: toISO(addDays(t, 10)),
      status: 'open', paused: false, missing: false, peopleFull: false,
      reports: [
        { id: 1, nick: '민지', amount: 50000 },
        { id: 2, nick: '지수', amount: 30000 },
        { id: 3, nick: '현우', amount: 40000 }
      ],
      inviteMsg: 0, closingMsg: 0, closingShared: false, received: false, correctionExpired: false,
      accountDeleted: false, endedAt: null
    };
    if (kind === 'open0') f.reports = [];
    if (kind === 'full' || kind === 'expired') {
      f.status = 'full'; f.endedAt = toISO(t); f.deadline = toISO(addDays(t, 1)); f.birthday = toISO(addDays(t, 2));
      f.reports = f.reports.concat([
        { id: 4, nick: '하은', amount: 50000 }, { id: 5, nick: '도윤', amount: 40000 },
        { id: 6, nick: '서연', amount: 30000 }, { id: 7, nick: '예준', amount: 40000 },
        { id: 8, nick: '지아', amount: 40000, byHost: true }
      ]);
      if (kind === 'expired') { f.correctionExpired = true; f.endedAt = toISO(addDays(t, -8)); }
    }
    if (kind === 'closed') {
      f.status = 'closed'; f.endedAt = toISO(t); f.deadline = toISO(t); f.birthday = toISO(addDays(t, 1));
      f.reports = f.reports.concat([
        { id: 4, nick: '하은', amount: 50000 }, { id: 5, nick: '도윤', amount: 40000 },
        { id: 6, nick: '서연', amount: 30000 }
      ]);
    }
    if (kind === 'account') {
      f.recvType = 'account'; f.link = ''; f.bank = 'KB국민은행'; f.account = '123-456-789012'; f.holder = '윤서진';
    }
    return f;
  }

  var SCENARIOS = [
    ['reset', '처음 상태 (펀딩 없음)'],
    ['open', '진행 중 40%'],
    ['open0', '진행 중 · 0명'],
    ['account', '진행 중 · 계좌번호만'],
    ['full', '끝남 · 다 모였어요 107%'],
    ['closed', '끝남 · 마감 80%'],
    ['expired', '정정 기간 지남'],
    ['paused', '운영자가 멈춤'],
    ['missing', '없는 링크'],
    ['peopleFull', '참여 인원 다 참'],
    ['onceYear', '1년 안에 이미 엶'],
    ['friendReset', '친구 기록 지우기']
  ];
  function applyScenario(id) {
    if (id === 'reset') { Store.reset(); return; }
    Store.update(function (s) {
      if (id === 'friendReset') { s.friend = blank().friend; return; }
      if (id === 'onceYear') { s.funding = null; s.flags.openedThisYear = true; s.login = true; return; }
      s.login = true;
      s.flags.openedThisYear = false;
      s.friend = blank().friend;
      if (id === 'paused') { s.funding = sampleFunding('open'); s.funding.paused = true; return; }
      if (id === 'missing') { s.funding = sampleFunding('open'); s.funding.missing = true; return; }
      if (id === 'peopleFull') { s.funding = sampleFunding('open'); s.funding.peopleFull = true; return; }
      s.funding = sampleFunding(id);
    });
  }

  /* ---------- 이미지 자리: 파일이 없으면 글자 상자로 ---------- */
  function imgFallback(img) {
    if (img.dataset.fallbackDone) return;
    img.dataset.fallbackDone = '1';
    var ph = document.createElement('div');
    ph.className = 'img-ph ' + (img.className || '');
    ph.textContent = '[이미지: ' + (img.dataset.desc || img.alt || '그림') + ']';
    if (img.alt) { ph.setAttribute('role', 'img'); ph.setAttribute('aria-label', img.alt); }
    else ph.setAttribute('aria-hidden', 'true');
    img.style.display = 'none';
    img.insertAdjacentElement('afterend', ph);
  }
  window.addEventListener('error', function (e) {
    var t = e.target;
    if (t && t.tagName === 'IMG') imgFallback(t);
  }, true);
  function imgTag(src, desc, alt, cls) {
    return '<img src="' + src + '" alt="' + (alt || '') + '" data-desc="' + desc + '" class="' + (cls || '') + '">';
  }

  /* ---------- 짧은 알림 ---------- */
  var toastTimer;
  function toast(msg) {
    var el = document.getElementById('app-toast');
    if (!el) {
      el = document.createElement('div'); el.id = 'app-toast'; el.className = 'toast';
      el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    el.textContent = msg; el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('show'); }, 2500);
  }
  function toastNext(msg) { sessionStorage.setItem('bdf_toast', msg); }
  function showPendingToast() {
    var m = sessionStorage.getItem('bdf_toast');
    if (m) { sessionStorage.removeItem('bdf_toast'); setTimeout(function () { toast(m); }, 150); }
  }

  /* ---------- 확인 창 · 아래 창 ---------- */
  function trapFocus(container, dim, onEsc) {
    dim.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && onEsc) { onEsc(); return; }
      if (e.key !== 'Tab') return;
      var f = container.querySelectorAll('button, a[href], input, select, [tabindex]:not([tabindex="-1"])');
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });
  }
  /* 가운데 확인 창. 바깥을 눌러도 닫히지 않음 */
  function modal(opts) {
    return new Promise(function (resolve) {
      var opener = document.activeElement;
      var dim = document.createElement('div'); dim.className = 'dim';
      var id = 'm' + Date.now();
      dim.innerHTML = '<div class="modal" role="dialog" aria-modal="true" aria-labelledby="' + id + '">' +
        '<h2 id="' + id + '">' + opts.title + '</h2>' +
        (opts.desc ? '<div class="desc">' + opts.desc + '</div>' : '') +
        '<div class="btns">' +
        (opts.cancel ? '<button type="button" class="btn-secondary" data-r="0">' + opts.cancel + '</button>' : '<span></span>') +
        '<button type="button" class="btn-primary" data-r="1">' + opts.ok + '</button></div></div>';
      document.body.appendChild(dim);
      var box = dim.querySelector('.modal');
      function close(r) { dim.remove(); if (opener && opener.focus) opener.focus(); resolve(r); }
      dim.querySelectorAll('[data-r]').forEach(function (b) {
        b.addEventListener('click', function () { close(b.dataset.r === '1'); });
      });
      trapFocus(box, dim, opts.cancel ? function () { close(false); } : null);
      (dim.querySelector('[data-r="1"]')).focus();
    });
  }
  /* 아래 창. contentHtml 안의 [data-close] 버튼은 닫기, 반환값으로 dim 요소를 줌 */
  function sheet(opts) {
    var opener = document.activeElement;
    var dim = document.createElement('div'); dim.className = 'dim sheet-dim';
    var id = 's' + Date.now();
    dim.innerHTML = '<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="' + id + '">' +
      '<div class="handle" aria-hidden="true"></div>' +
      '<div class="sheet-head"><h2 id="' + id + '">' + opts.title + '</h2>' +
      '<button type="button" class="btn-text" data-close aria-label="닫기">닫기</button></div>' +
      '<div class="sheet-body">' + opts.html + '</div></div>';
    document.body.appendChild(dim);
    var box = dim.querySelector('.sheet');
    var api = {
      el: dim,
      close: function () { dim.remove(); if (opener && opener.focus) opener.focus(); if (opts.onClose) opts.onClose(); }
    };
    dim.querySelectorAll('[data-close]').forEach(function (b) { b.addEventListener('click', api.close); });
    trapFocus(box, dim, api.close);
    var first = box.querySelector('.sheet-body input, .sheet-body button, .sheet-body select') || box.querySelector('[data-close]');
    first.focus();
    return api;
  }
  /* 서비스 밖(송금 앱 · 공유 창 · 설문지 · 카카오 동의) 흉내. 프로토타입이라 실제로 나가지 않음 */
  function outside(opts) {
    var s = sheet({
      title: opts.title,
      html: '<p class="mt-s"><span class="outside-label">서비스 밖 화면 (시연)</span></p>' +
        '<div class="mt-m body2">' + opts.html + '</div>' +
        '<div class="mt-l" style="display:flex;flex-direction:column;gap:8px">' +
        (opts.actions || []).map(function (a, i) {
          return '<button type="button" class="' + (i === 0 ? 'btn-primary' : 'btn-secondary') + '" data-act="' + i + '">' + a.label + '</button>';
        }).join('') + '</div>',
      onClose: opts.onClose
    });
    s.el.querySelectorAll('[data-act]').forEach(function (b) {
      b.addEventListener('click', function () {
        var a = opts.actions[+b.dataset.act];
        s.el.remove();
        if (a.run) a.run();
      });
    });
    return s;
  }
  function copyText(text) {
    try { if (navigator.clipboard) navigator.clipboard.writeText(text).catch(function () {}); } catch (e) { /* 복사 실패는 무시 */ }
  }

  /* ---------- 공통 부품 (Web Components) ---------- */
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* 위쪽 막대: <app-header title="" back="파일" step="1" close="파일" right="문의"> */
  customElements.define('app-header', class extends HTMLElement {
    connectedCallback() {
      if (this._done) return; this._done = true;
      var title = this.getAttribute('title') || '', back = this.getAttribute('back'),
        step = this.getAttribute('step'), close = this.getAttribute('close'), right = this.getAttribute('right'),
        brand = this.hasAttribute('brand');
      this.removeAttribute('title');
      var html;
      if (brand) {
        html = '<header class="topbar brand"><p class="brand-name">' + esc(CONFIG.serviceName) + '</p></header>';
      } else {
        html = '<header class="topbar">' +
          '<span class="left">' + (back ? '<a class="icon-btn" id="hdr-back" href="' + esc(back) + '" aria-label="뒤로">' +
            '<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></a>' : '') + '</span>' +
          '<h1>' + esc(title) + '</h1>' +
          '<span class="right">' +
          (step ? '<span aria-label="7단계 중 ' + step + '단계">' + step + '/7</span>' : '') +
          (close ? '<a class="btn-text" href="' + esc(close) + '">닫기</a>' : '') +
          (right === '문의' ? '<a class="btn-text" href="mailto:help@example.com">문의</a>' : '') +
          '</span></header>';
        if (step) {
          html += '<div class="stepbar" aria-hidden="true">';
          for (var i = 1; i <= 7; i++) html += '<span class="' + (i <= +step ? 'on' : '') + '"></span>';
          html += '</div>';
        }
      }
      this.innerHTML = html;
    }
  });

  /* 화면 아래 안내줄 + 시험용 상태 바꾸기 */
  customElements.define('app-footer', class extends HTMLElement {
    connectedCallback() {
      if (this._done) return; this._done = true;
      this.innerHTML =
        '<footer class="app-footer">' +
        '<p>문의 · 신고: ' + esc(CONFIG.helpMail) + '</p>' +
        '<a href="#" id="privacy-link">개인정보 처리방침</a>' +
        '</footer>' +
        '<details class="test-panel"><summary>시험용 상태 바꾸기 (프로토타입 전용)</summary>' +
        '<div class="tp-body">' +
        SCENARIOS.map(function (s) { return '<button type="button" data-scn="' + s[0] + '">' + s[1] + '</button>'; }).join('') +
        '<div class="tp-links"><a href="' + PAGES.p00 + '">주인공 입구(00)</a><a href="' + PAGES.p11 + '">내 펀딩(11)</a>' +
        '<a href="' + PAGES.p15 + '">친구 초대 링크(15)</a></div>' +
        '</div></details>';
      this.querySelector('#privacy-link').addEventListener('click', function (e) {
        e.preventDefault();
        modal({ title: '개인정보 처리방침', desc: '시범 운영판 처리방침은 준비 중이에요. 받는 정보는 카카오 닉네임, 친구가 쓴 별명과 금액뿐이에요.', ok: '확인' });
      });
      this.querySelectorAll('[data-scn]').forEach(function (b) {
        b.addEventListener('click', function () {
          applyScenario(b.dataset.scn);
          toastNext('시험용 상태를 "' + b.textContent + '"(으)로 바꿨어요');
          location.reload();
        });
      });
    }
  });

  /* 모인 정도 알약 띠 + 막대: <progress-pill>. render(f, opts)로 그림 */
  customElements.define('progress-pill', class extends HTMLElement {
    render(f, opts) {
      opts = opts || {};
      var p = opts.percent != null ? opts.percent : percent(f), n = opts.count != null ? opts.count : cheerCount(f);
      var label;
      if (f.status === 'full') label = '다 모였어요 ' + p + '% · ' + n + '명이 축하했어요';
      else if (f.status === 'closed') label = '마감됐어요 ' + p + '% · ' + n + '명이 축하했어요';
      else label = p + '% 모였어요 · ' + n + '명이 축하했어요';
      if (opts.label) label = opts.label;
      this.innerHTML = '<div class="progress-wrap"><div class="progress-pill"><span class="ck" aria-hidden="true">✓</span>' +
        '<span class="pp-text">' + label + '</span></div></div>' +
        '<div class="bar" role="img" aria-label="' + label + '"><span></span></div>';
      var bar = this.querySelector('.bar > span');
      var from = opts.from != null ? opts.from : 0;
      bar.style.width = Math.min(from, 100) + '%';
      requestAnimationFrame(function () { requestAnimationFrame(function () { bar.style.width = Math.min(p, 100) + '%'; }); });
      var pill = this.querySelector('.progress-pill'), wrap = this.querySelector('.progress-wrap');
      window.addEventListener('scroll', function () {
        pill.classList.toggle('stuck', wrap.getBoundingClientRect().top <= 8.5 && window.scrollY > 0);
      }, { passive: true });
    }
  });

  /* 주 버튼 처리 중 표시 */
  function busy(btn, text) {
    btn.disabled = true; btn.setAttribute('aria-busy', 'true');
    btn.innerHTML = '<span class="spinner" aria-hidden="true"></span>' + text;
  }
  function qs(name) { return new URLSearchParams(location.search).get(name); }

  document.addEventListener('DOMContentLoaded', showPendingToast);

  window.BDF = {
    CONFIG: CONFIG, PAGES: PAGES, TEXT: TEXT, Store: Store,
    navigateTo: navigateTo, getPageData: getPageData, clearPageData: clearPageData,
    saveFormData: saveFormData, restoreFormData: restoreFormData,
    won: won, manWon: manWon, parseMoney: parseMoney, bindMoneyInput: bindMoneyInput,
    today0: today0, addDays: addDays, toISO: toISO, fromISO: fromISO, fmtDate: fmtDate, fmtDateDay: fmtDateDay,
    fmtNight: fmtNight, daysLeft: daysLeft,
    total: total, percent: percent, cheerCount: cheerCount, activeReports: activeReports, isEnded: isEnded,
    correctionUntil: correctionUntil, resultRule: resultRule, recommend: recommend, portion: portion,
    sampleFunding: sampleFunding, applyScenario: applyScenario,
    imgTag: imgTag, toast: toast, toastNext: toastNext, modal: modal, sheet: sheet, outside: outside,
    copyText: copyText, busy: busy, qs: qs, esc: esc
  };
})();
