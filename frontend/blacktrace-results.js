(() => {
  'use strict';

  const page = document.querySelector('#model-results');
  const scanner = document.querySelector('#scanner');
  const navigation = [...document.querySelectorAll('.sidebar .nav-item')];
  const breadcrumb = document.querySelector('.breadcrumbs strong');
  const number = new Intl.NumberFormat('en-US');
  const percent = value => (value * 100).toFixed(2) + '%';
  const classes = ['Normal', 'Phishing'];
  const cells = ['TN', 'FP', 'FN', 'TP'];
  let requested = false;

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function panel(title) {
    const section = element('section', undefined, 'bt-panel');
    section.append(element('h2', title));
    return section;
  }

  function details(panel, rows) {
    const list = element('dl', undefined, 'bt-details');
    for (const [label, value] of rows) {
      const row = element('div');
      row.append(element('dt', label), element('dd', value));
      list.append(row);
    }
    panel.append(list);
  }

  function svg(tag, attributes, label) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (label !== undefined) node.textContent = label;
    return node;
  }

  function accuracyChart(models) {
    const chart = svg('svg', {
      viewBox: '0 0 720 240',
      role: 'img',
      'aria-label': models.map(([name, model]) => name + ' accuracy ' + percent(model.accuracy)).join(', '),
      class: 'bt-accuracy-chart'
    });
    for (const tick of [0, 25, 50, 75, 100]) {
      const y = 202 - tick * 1.64;
      chart.append(
        svg('line', { x1: 54, y1: y, x2: 706, y2: y, class: 'bt-gridline' }),
        svg('text', { x: 46, y: y + 4, 'text-anchor': 'end' }, tick + '%')
      );
    }
    models.forEach(([name, model], index) => {
      const x = 160 + index * 216;
      const height = model.accuracy * 164;
      const y = 202 - height;
      chart.append(
        svg('rect', { x: x - 52, y, width: 104, height, rx: 5, class: 'bt-bar bt-bar-' + index }),
        svg('text', { x, y: y - 9, 'text-anchor': 'middle', class: 'bt-bar-label' }, percent(model.accuracy)),
        svg('text', { x, y: 227, 'text-anchor': 'middle' }, name)
      );
    });
    return chart;
  }

  function matrixPanel(name, model) {
    const card = panel(name + ' confusion matrix');
    const table = element('table', undefined, 'bt-matrix');
    table.append(element('caption', 'Rows = actual · Columns = predicted'));
    const header = table.createTHead().insertRow();
    for (const label of ['Actual', ...classes]) {
      const th = element('th', label);
      th.scope = 'col';
      header.append(th);
    }
    const body = table.createTBody();
    model.confusion_matrix.forEach((values, rowIndex) => {
      const row = body.insertRow();
      const label = element('th', classes[rowIndex]);
      label.scope = 'row';
      row.append(label);
      values.forEach((value, columnIndex) => {
        const cell = row.insertCell();
        cell.className = rowIndex === columnIndex ? 'bt-correct' : 'bt-error';
        cell.append(element('strong', number.format(value)), element('small', cells[rowIndex * 2 + columnIndex]));
      });
    });
    card.append(table);
    details(card, [
      ['Precision', percent(model.precision)],
      ['Recall', percent(model.recall)],
      ['F1 score', percent(model.f1)],
      ['ROC AUC', model.roc_auc.toFixed(4)]
    ]);
    return card;
  }

  function render(data) {
    const models = [['SVM', data.svm], ['KNN', data.knn], ['Combined', data.ensemble]];
    const training = data.training;
    const hero = element('header', undefined, 'bt-hero');
    const title = element('h1', 'Results & ');
    title.id = 'model-results-title';
    title.append(element('em', 'Analytics'));
    hero.append(
      element('div', 'LINK SECURITY / MODEL EVALUATION', 'eyebrow'),
      title,
      element('p', 'Performance on the saved test set of ' + number.format(training.test_count) + ' URLs.')
    );

    const scores = element('div', undefined, 'bt-grid');
    for (const [name, model] of models) {
      const card = panel(name + ' accuracy');
      card.append(element('strong', percent(model.accuracy), 'bt-score'));
      scores.append(card);
    }

    const comparison = panel('Accuracy comparison');
    const best = models.reduce((leader, model) => model[1].accuracy > leader[1].accuracy ? model : leader);
    comparison.append(
      accuracyChart(models),
      element('p', best[0] + ' had the highest test accuracy at ' + percent(best[1].accuracy) + '.', 'bt-note')
    );

    const matrices = element('section');
    matrices.append(element('h2', 'Confusion matrices', 'bt-section-title'));
    const matrixGrid = element('div', undefined, 'bt-grid');
    matrixGrid.append(...models.map(([name, model]) => matrixPanel(name, model)));
    matrices.append(matrixGrid, element('p',
      'TN: Normal correctly identified · FP: Normal flagged as Phishing · FN: Phishing missed · TP: Phishing correctly identified',
      'bt-note'));

    const variables = panel('X and y variables');
    details(variables, [
      ['X · Independent variables', 'URL character patterns extracted from the hostname, path and query text.'],
      ['y · Target variable', 'URL class label. 0 = Normal (negative), 1 = Phishing (positive).']
    ]);

    const features = panel('Feature extraction');
    details(features, [
      ['SVM input', 'Character TF-IDF, n-grams of length 2–5.'],
      ['Saved SVM feature examples', 'lo, log, logi, login, www, .com'],
      ['KNN input', '64 normalized Truncated SVD components derived from the same TF-IDF features.'],
      ['KNN component names', 'Component 1 through Component 64. Each combines multiple n-grams.']
    ]);

    const dataset = panel('Dataset information');
    details(dataset, [
      ['Training', number.format(training.fit_count)],
      ['Validation', number.format(training.validation_count)],
      ['Testing', number.format(training.test_count)],
      ['Total rows across splits', number.format(training.fit_count + training.validation_count + training.test_count)],
      ['Target classes', '2']
    ]);
    const summary = element('div', undefined, 'bt-grid');
    summary.append(variables, features, dataset);

    page.replaceChildren(hero, scores, comparison, matrices, summary, element('p', training.note, 'bt-note'));
  }

  async function load() {
    requested = true;
    const loading = element('p', 'Loading saved evaluation…');
    loading.setAttribute('role', 'status');
    page.replaceChildren(loading);
    try {
      const response = await fetch('/api/model-results');
      if (!response.ok) throw new Error('Saved metrics unavailable');
      render(await response.json());
    } catch {
      const message = element('p', 'Could not load the saved model evaluation.');
      message.setAttribute('role', 'alert');
      const retry = element('button', 'Retry', 'secondary-button');
      retry.type = 'button';
      retry.addEventListener('click', load);
      page.replaceChildren(message, retry);
    }
  }

  function showSection() {
    const hash = window.location.hash || '#scanner';
    const resultsOpen = hash === '#model-results';
    const leavingResults = scanner.hidden && !resultsOpen;
    scanner.hidden = resultsOpen;
    page.hidden = !resultsOpen;
    breadcrumb.textContent = resultsOpen ? 'RESULTS' : 'URL SCANNER';

    for (const link of navigation) {
      const current = link.hash === hash;
      link.classList.toggle('active', current);
      if (current) link.setAttribute('aria-current', resultsOpen ? 'page' : 'location');
      else link.removeAttribute('aria-current');
    }
    if (resultsOpen) {
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (!requested) load();
    } else if (leavingResults) {
      const target = navigation.find(link => link.hash === hash);
      if (target) document.getElementById(hash.slice(1)).scrollIntoView();
    }
  }

  window.addEventListener('hashchange', showSection);
  showSection();
})();
