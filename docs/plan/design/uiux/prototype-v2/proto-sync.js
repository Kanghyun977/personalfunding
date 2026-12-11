/* 프로토타입 ↔ Supabase 잇기 (2026-12-11)
   - 주인공이 연 펀딩을 Supabase에 저장하고, 초대 링크(15-초대보기.html?f=코드)를 다른 휴대폰에서 열면 같은 펀딩이 보임
   - 친구의 "보냈어요"는 Supabase에 쌓이고, 주인공 화면을 열 때 반영됨
   - supabase-config.js가 없거나 연결이 안 되면 예전처럼 이 브라우저 안에서만 동작함
   - common.js 다음, 각 화면 스크립트 앞에서 불러옴 */
(function () {
  'use strict';
  var B = window.BDF, CFG = window.SUPABASE_CONFIG;
  if (!B || !CFG || !CFG.url || !CFG.anonKey) return;

  var HOST_BACKUP = 'bdf_host_backup_v1';
  var FRIEND_PAGES = ['p15', 'p16', 'p17', 'p18', 'p19'];
  var NEUTRAL_PAGES = ['p20'];
  var file = decodeURIComponent(location.pathname.split('/').pop() || '');
  var pageId = Object.keys(B.PAGES).filter(function (k) { return B.PAGES[k] === file; })[0] || '';
  var isFriendPage = FRIEND_PAGES.indexOf(pageId) >= 0;
  var isHostPage = pageId && !isFriendPage && NEUTRAL_PAGES.indexOf(pageId) < 0;

  function rpc(fn, args, keepalive) {
    return fetch(CFG.url.replace(/\/$/, '') + '/rest/v1/rpc/' + fn, {
      method: 'POST', keepalive: !!keepalive,
      headers: { 'Content-Type': 'application/json', apikey: CFG.anonKey, Authorization: 'Bearer ' + CFG.anonKey },
      body: JSON.stringify(args)
    }).then(function (r) { if (!r.ok) throw new Error('rpc ' + fn + ' ' + r.status); return r.json(); });
  }
  function randStr(n) {
    var abc = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789', a = new Uint8Array(n), s = '';
    crypto.getRandomValues(a);
    for (var i = 0; i < n; i++) s += abc[a[i] % abc.length];
    return s;
  }
  function blankFriend() { return { amount: 0, nick: '', reported: false, pendingReturn: false, prevPercent: 0 }; }
  function missingFunding() { return { missing: true, reports: [], status: 'open' }; }

  /* ---------- 저장할 때 Supabase로도 보냄 ---------- */
  var rawGet = B.Store.get, rawSet = B.Store.set;
  var lastSent = '';
  B.Store.set = function (s) {
    if (s.mode === 'friend') {
      // 친구 모드: 펀딩 내용은 보내지 않고, "보냈어요"만 한 번 보냄
      if (s.friend && s.friend.reported && !s.friend.synced && s.friendCode) {
        s.friend.synced = true;
        rpc('proto_add_report', { p_code: s.friendCode, p_nick: s.friend.nick, p_amount: s.friend.amount }, true)
          .catch(function () { /* 연결 실패: 이 휴대폰 안에서만 반영 */ });
      }
      return rawSet(s);
    }
    var f = s.funding;
    if (f && !f.missing) {
      if (!f.remoteCode) { f.remoteCode = randStr(10); s.hostKey = randStr(24); f._v = 0; }
      var body = JSON.stringify(withoutLocal(f));
      if (body !== lastSent) {
        var prev = rawGet();
        var changed = !prev.funding || prev.funding.remoteCode !== f.remoteCode ||
          JSON.stringify(withoutLocal(prev.funding)) !== body;
        if (changed) { f._v = (f._v || 0) + 1; body = JSON.stringify(withoutLocal(f)); }
        lastSent = body;
        push(f.remoteCode, s.hostKey, f, s.nickname);
      }
    }
    return rawSet(s);
  };
  function withoutLocal(f) {
    var o = {}; Object.keys(f).forEach(function (k) { if (k !== '_v') o[k] = f[k]; }); return o;
  }
  function push(code, key, f, nick) {
    var data = {}; Object.keys(f).forEach(function (k) { if (k !== 'remoteCode') data[k] = f[k]; });
    rpc('proto_save_funding', { p_code: code, p_key: key, p_data: data, p_host_nick: nick }, true)
      .catch(function () { /* 연결 실패: 다음 저장 때 다시 보냄 */ lastSent = ''; });
  }

  /* 초대 링크 (10-초대알리기에서 씀) */
  B.shareLink = function () {
    var f = rawGet().funding;
    var base = location.href.replace(/[^/]*$/, '');
    return f && f.remoteCode ? base + encodeURI(B.PAGES.p15) + '?f=' + f.remoteCode : base + encodeURI(B.PAGES.p15);
  };

  /* ---------- 화면 스크립트를 Supabase에서 받아 온 뒤에 실행 ---------- */
  var queue = [], released = false, origAdd = document.addEventListener;
  document.addEventListener = function (type, fn, opt) {
    if (type === 'DOMContentLoaded' && !released) { queue.push(fn); return; }
    return origAdd.call(document, type, fn, opt);
  };
  function release() {
    if (released) return; released = true;
    document.addEventListener = origAdd;
    function run() { queue.forEach(function (fn) { try { fn.call(document, new Event('DOMContentLoaded')); } catch (e) { console.error(e); } }); }
    if (document.readyState === 'loading') origAdd.call(document, 'DOMContentLoaded', run); else run();
  }
  setTimeout(release, 4000); // 너무 늦으면 가진 것으로 그림

  function setRaw(s) { lastSent = s.funding ? JSON.stringify(withoutLocal(s.funding)) : ''; rawSet(s); }

  function pullFriend(code, keepFriend) {
    return rpc('proto_get_public', { p_code: code }).then(function (pub) {
      var s = rawGet();
      if (s.mode !== 'friend') {
        localStorage.setItem(HOST_BACKUP, JSON.stringify(s));
      }
      var sameCode = s.mode === 'friend' && s.friendCode === code;
      var friend = (sameCode || keepFriend) ? s.friend : blankFriend();
      var mine = sameCode && s.funding && s.funding.reports ? s.funding.reports.filter(function (r) { return r.mine; }) : [];
      var f = pub || missingFunding();
      // 방금 알린 내 몫이 서버에 아직 없으면 화면에만 더해 둠
      if (pub && mine.length && friend.reported && !friend.synced) f.reports = f.reports.concat(mine);
      setRaw({ mode: 'friend', friendCode: code, login: false, nickname: (pub && pub.hostNick) || '주인공',
        draft: s.draft, funding: f, flags: s.flags || { openedThisYear: false }, friend: friend });
    });
  }

  function pullHost(s) {
    var f = s.funding;
    return rpc('proto_get_host', { p_code: f.remoteCode, p_key: s.hostKey }).then(function (srv) {
      if (!srv) return;
      var cur = rawGet(), lf = cur.funding;
      if (!lf || lf.remoteCode !== f.remoteCode) return;
      if ((srv._v || 0) > (lf._v || 0)) {
        srv.remoteCode = lf.remoteCode; cur.funding = srv;
      } else {
        // 내 쪽이 최신: 서버에만 있는 친구 신고만 더함
        var ids = {}; lf.reports.forEach(function (r) { ids[r.id] = 1; });
        (srv.reports || []).forEach(function (r) { if (r.id < 0 && !ids[r.id]) lf.reports.push(r); });
        if (srv.status === 'full' && lf.status === 'open') { lf.status = 'full'; lf.endedAt = srv.endedAt; }
      }
      setRaw(cur);
    });
  }

  var s0 = rawGet(), code = B.qs('f'), job = null;
  if (isFriendPage && code) {
    if (s0.mode !== 'friend' && s0.funding && s0.funding.remoteCode === code && s0.hostKey) job = pullHost(s0); // 내 링크를 내가 엶
    else job = pullFriend(code, false);
  } else if (isFriendPage && s0.mode === 'friend' && s0.friendCode) {
    job = pullFriend(s0.friendCode, true);
  } else if (pageId === 'p20' && s0.mode === 'friend' && s0.friendCode) {
    job = pullFriend(s0.friendCode, true);
  } else if (isHostPage && s0.mode === 'friend') {
    // 친구 화면을 보다가 주인공 화면으로 오면 원래 주인공 상태로 돌려놓음
    var back = null; try { back = JSON.parse(localStorage.getItem(HOST_BACKUP)); } catch (e) { back = null; }
    localStorage.removeItem(HOST_BACKUP);
    if (back && back.mode !== 'friend') setRaw(back); else B.Store.reset();
    var s1 = rawGet();
    if (s1.funding && s1.funding.remoteCode && s1.hostKey) job = pullHost(s1);
  } else if (isHostPage && s0.funding && s0.funding.remoteCode && s0.hostKey) {
    job = pullHost(s0);
  }
  if (job) job.catch(function (e) { console.warn('Supabase 연결 실패, 이 브라우저 안의 상태로 보여요', e); }).then(release);
  else release();
})();
