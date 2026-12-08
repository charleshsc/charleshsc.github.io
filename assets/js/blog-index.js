const search = document.querySelector('#blog-search');
const filters = [...document.querySelectorAll('[data-filter]')];
const articles = [...document.querySelectorAll('[data-article-type]')];
const emptyMessage = document.querySelector('.blog-empty');
let activeFilter = 'all';

function updateArticles() {
  const queryWords = search.value.normalize('NFKC').toLowerCase().trim().split(/\s+/);
  let visibleCount = 0;

  for (const article of articles) {
    const matchesCategory = activeFilter === 'all' || article.dataset.articleType === activeFilter;
    const text = article.textContent.normalize('NFKC').toLowerCase();
    article.hidden = !matchesCategory || !queryWords.every(word => text.includes(word));
    visibleCount += Number(!article.hidden);
  }

  emptyMessage.hidden = visibleCount > 0;
}

for (const filter of filters) {
  filter.addEventListener('click', () => {
    activeFilter = filter.dataset.filter;
    for (const button of filters) {
      button.setAttribute('aria-pressed', String(button === filter));
    }
    updateArticles();
  });
}

search.addEventListener('input', updateArticles);
search.closest('.blog-search').hidden = false;
document.querySelector('.blog-filters').hidden = false;
updateArticles();
