const menuBtn = document.querySelector('.menu-btn');
const nav = document.querySelector('nav');
if (menuBtn) menuBtn.addEventListener('click', () => nav.classList.toggle('open'));
document.querySelectorAll('.chips button').forEach(btn => btn.addEventListener('click', () => {
    document.querySelectorAll('.chips button').forEach(x => x.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.book-card').forEach(card => card.style.display = btn.textContent === '전체' || card.dataset.genre === btn.textContent ? 'block' : 'none')
}));
document.querySelectorAll('.heart').forEach(btn => btn.addEventListener('click', e => {
    e.preventDefault();
    btn.textContent = btn.textContent === '♡' ? '♥' : '♡';
    btn.classList.toggle('on')
}));
const likeBtn = document.querySelector('#likeBtn');
if (likeBtn) likeBtn.addEventListener('click', async () => {
    const r = await fetch(`/book/${likeBtn.dataset.id}/like`, {
        method: 'POST'
    });
    const data = await r.json();
    if (!r.ok) {
        alert(data.message);
        location.href = '/login';
        return
    }
    likeBtn.querySelector('span').textContent = data.liked ? '좋아요 취소' : '좋아요';
    likeBtn.firstChild.textContent = data.liked ? '♥ ' : '♡ '
});
const observer = new IntersectionObserver(entries => entries.forEach(e => {
    if (e.isIntersecting) e.target.classList.add('show')
}), {
    threshold: .12
});
document.querySelectorAll('.section,.genre-row').forEach(el => observer.observe(el));