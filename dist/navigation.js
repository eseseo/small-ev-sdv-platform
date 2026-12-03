(() => {
  const nav = document.createElement('nav');
  nav.className = 'document-navigation';
  nav.setAttribute('aria-label', '문서 이동');
  const back = document.createElement('button');
  back.type = 'button';
  back.textContent = '뒤로';
  back.addEventListener('click', () => {
    let internal = false;
    try { internal = new URL(document.referrer).origin === location.origin; } catch (_) {}
    if (internal && history.length > 1) history.back();
    else location.assign('./index.html');
  });
  const home = document.createElement('a');
  home.href = './index.html';
  home.textContent = '전체 문서';
  const read = document.createElement('a');
  read.href = './vehicle-readonly.html';
  read.textContent = '차량 상태 조회';
  const architecture = document.createElement('a'); architecture.href = './architecture-v02.html'; architecture.textContent = '전체 아키텍처 v0.2'; nav.append(back, home, architecture, read);
  document.body.prepend(nav);
})();
