// Static hosting only. Keep assessment data on the device and out of URLs.
(() => {
  const form = document.getElementById('local-assessment');
  const careers = JSON.parse(document.getElementById('career-data').textContent);
  const section = document.createElement('section');
  section.className = 'medium';
  section.hidden = true;
  document.querySelector('main').append(section);
  const original = [...document.querySelectorAll('main > :not(.medium)')];

  function add(parent, tag, text, cls) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined) el.textContent = text;
    parent.append(el);
    return el;
  }

  function score(student, career) {
    const interested = student.interests === career.interest;
    const reasons = interested ? ['Your interests match this career.'] : [];
    const gaps = [];
    let weight = 0, total = 0;
    for (const [key, target] of Object.entries(career.skills)) {
      const current = Number(student[key]);
      const skill = form.elements.namedItem(key).labels[0].firstChild.textContent.trim();
      weight += target;
      total += Math.min(current / target, 1) * 100 * target;
      const gap = target - current;
      if (gap > 0) gaps.push({skill, current, target, gap});
      else reasons.push('You meet the practice target for ' + skill + '.');
    }
    if (!reasons.length) reasons.push('This match is based on your overall skill ratings.');
    const raw = Math.min(100, total / weight * 0.85 + (interested ? 15 : 0));
    // Python round(x, 1) breaks exactly representable ties toward even.
    const points = raw % 1 === 0.25 ? Math.floor(raw) + 0.2 : Number(raw.toFixed(1));
    const weeks = Math.max(1, Math.ceil(gaps.reduce((n, g) => n + g.gap * 6, 0) / student.hours));
    return {career, points, weeks, reasons: reasons.slice(0, 4), gaps: gaps.sort((a, b) => b.gap - a.gap)};
  }

  function showMatch(result, index) {
    const {career, points, weeks, reasons, gaps} = result;
    const details = add(section, 'details', undefined, 'match');
    details.open = index === 0;
    const summary = add(details, 'summary', (index + 1) + '. ' + career.name + ' ');
    add(summary, 'b', points.toFixed(1) + '%');
    const body = add(details, 'div', undefined, 'match-body');
    add(body, 'p', career.description);
    add(body, 'a', career.name + ' roadmap and project →', 'text-link').href = '/careers/' + career.slug + '/';
    const list = add(body, 'ul');
    reasons.forEach(reason => add(list, 'li', reason));
    if (gaps.length) {
      const table = add(add(body, 'div', undefined, 'table-wrap'), 'table');
      const header = add(table, 'tr');
      ['Skill', 'Your level', 'Target', 'Gap', 'Level'].forEach(x => add(header, 'th', x));
      gaps.forEach(g => {
        const row = add(table, 'tr');
        [g.skill, g.current + '/5', g.target + '/5', g.gap, g.gap >= 3 ? 'High' : g.gap === 2 ? 'Medium' : 'Low']
          .forEach(x => add(row, 'td', x));
      });
    } else add(body, 'p', 'You meet all practice targets for this role.');
    add(body, 'p', 'Estimated practice time at your pace is ' + weeks + (weeks === 1 ? ' week.' : ' weeks.'));
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    const student = Object.fromEntries(new FormData(form));
    const ranked = careers.map(career => score(student, career)).sort((a, b) => b.points - a.points);
    section.replaceChildren();
    const heading = add(section, 'h1', 'Your career matches');
    heading.tabIndex = -1;
    add(section, 'p', [student.name, student.degree, student.branch, student.interests, student.hours + ' hours/week'].join(' · '));
    const top = add(section, 'div', undefined, 'result-top');
    add(top, 'strong', 'Your top match: ' + ranked[0].career.name + ' — ' + ranked[0].points.toFixed(1) + '%');
    add(top, 'p', 'Skills count for 85% and interest for 15%. Allow six hours per missing skill point, rounded up to whole weeks with a minimum of one. These are planning estimates.');
    add(top, 'button', 'Print / Save as PDF', 'btn btn-light').onclick = () => window.print();
    ranked.forEach(showMatch);
    add(section, 'button', 'Edit answers', 'btn').onclick = () => {
      section.hidden = true;
      section.replaceChildren();
      original.forEach(el => el.hidden = false);
      form.elements.namedItem('name').focus();
    };
    original.forEach(el => el.hidden = true);
    section.hidden = false;
    heading.focus();
  });
  form.querySelector('button').disabled = false;
})();
