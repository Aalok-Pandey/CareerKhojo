// CareerKhojo — Refined JavaScript
// Kept from the original script.js: career search + print handling
// Added: smooth scroll + form submit loading text

// 1. Career search on the home page
// Typing in #search hides career cards whose data-search does not match.
var searchInput = document.querySelector('#search');
if (searchInput) {
  searchInput.addEventListener('input', function () {
    var query = searchInput.value.toLowerCase().trim();
    var visibleCount = 0;

    document.querySelectorAll('[data-search]').forEach(function (card) {
      card.hidden = !card.dataset.search.includes(query);
      if (!card.hidden) visibleCount++;
    });

    var emptyMessage = document.querySelector('#empty');
    if (emptyMessage) {
      emptyMessage.hidden = visibleCount > 0;
    }
  });
}

// 2. Print handling for the result page
// Open all recommendation details before printing, restore after.
window.addEventListener('beforeprint', function () {
  document.querySelectorAll('details.match').forEach(function (detail) {
    detail.dataset.wasOpen = detail.open;
    detail.open = true;
  });
});

window.addEventListener('afterprint', function () {
  document.querySelectorAll('details.match').forEach(function (detail) {
    detail.open = detail.dataset.wasOpen === 'true';
  });
});

// 3. Smooth scroll for links like #paths and #win
document.querySelectorAll('a[href^="#"]').forEach(function (link) {
  link.addEventListener('click', function (event) {
    var targetId = link.getAttribute('href');
    if (targetId.length > 1) {
      var target = document.querySelector(targetId);
      if (target) {
        event.preventDefault();
        target.scrollIntoView({ behavior: 'smooth' });
      }
    }
  });
});

// 4. Show "Checking your path..." on the assessment form
var assessmentForm = document.querySelector('form[action="/recommend"]');
if (assessmentForm) {
  assessmentForm.addEventListener('submit', function () {
    var button = assessmentForm.querySelector('button[type="submit"]');
    if (button) {
      button.textContent = 'Checking your path...';
      button.disabled = true;
    }
  });
}

// Restore the submit button on a back/forward cache return.
window.addEventListener('pageshow', function (event) {
  if (event.persisted && assessmentForm) {
    const button = assessmentForm.querySelector('button[type="submit"]');
    button.disabled = false;
    button.textContent = 'Get My Career Recommendations →';
  }
});
