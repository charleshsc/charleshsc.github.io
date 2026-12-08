if (typeof renderMathInElement === 'function') {
  renderMathInElement(document.querySelector('.blog-article__content'), {
    delimiters: [
      { left: '\\(', right: '\\)', display: false },
      { left: '\\[', right: '\\]', display: true },
    ],
    throwOnError: false,
  });
}
