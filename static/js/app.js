(() => {
  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => [...document.querySelectorAll(selector)];
  const bootstrap = window.CINEMATCH_BOOTSTRAP || {};
  let selectedMovies = [...(bootstrap.selectedMovies || [])];
  let searchTimer = null;

  const palettes = [
    ['#293b54', '#7fa1bb'], ['#493447', '#bd8297'], ['#51412f', '#c69a64'],
    ['#263f3b', '#70a99b'], ['#373050', '#9a86c8'], ['#4d3035', '#bf7c79'],
    ['#304151', '#7e9fb1'], ['#49432e', '#b9ab76']
  ];

  const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[char]));

  async function api(url, options = {}) {
    const response = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
      ...options
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.error || 'Something went wrong. Please try again.');
    return payload;
  }

  function genreSelection() {
    return $$('.genre-chip.selected').map((chip) => chip.dataset.genre);
  }

  function updateCounts() {
    $('#genre-count').textContent = `${genreSelection().length} selected`;
    $('#pick-count').textContent = `${selectedMovies.length} selected`;
  }

  function updateFeaturedButtons() {
    $$('.featured-movie').forEach((button) => {
      const selected = selectedMovies.some((movie) => movie.item_id === button.dataset.id);
      button.classList.toggle('is-selected', selected);
      button.querySelector('.featured-add').textContent = selected ? '✓' : '+';
    });
  }

  function renderSelected() {
    const container = $('#selected-movies');
    if (!selectedMovies.length) {
      container.innerHTML = '<div class="selected-empty">Your picks will appear here. Select from the suggestions below or search for a title.</div>';
    } else {
      container.innerHTML = selectedMovies.map((movie) => `
        <span class="selected-movie" title="${escapeHtml(movie.title)}">
          ${escapeHtml(movie.title)}${movie.release_year ? ` <small>(${movie.release_year})</small>` : ''}
          <button type="button" class="remove-movie" data-remove="${escapeHtml(movie.item_id)}" aria-label="Remove ${escapeHtml(movie.title)}">×</button>
        </span>`).join('');
      $$('.remove-movie').forEach((button) => button.addEventListener('click', () => removeMovie(button.dataset.remove)));
    }
    updateCounts();
    updateFeaturedButtons();
  }

  function addMovie(movie) {
    if (selectedMovies.some((entry) => entry.item_id === movie.item_id)) return;
    if (selectedMovies.length >= 12) {
      showMessage('You can pick up to 12 movies. Remove one to add another.');
      return;
    }
    selectedMovies.push(movie);
    renderSelected();
    $('#movie-search').value = '';
    $('#search-results').innerHTML = '';
    showMessage('Movie added to your taste profile.');
  }

  function removeMovie(itemId) {
    selectedMovies = selectedMovies.filter((movie) => movie.item_id !== itemId);
    renderSelected();
  }

  function showMessage(message, isError = false) {
    const node = $('#validation-message');
    node.textContent = message;
    node.classList.toggle('message-error', isError);
  }

  function movieSearch() {
    const input = $('#movie-search');
    input.addEventListener('input', () => {
      clearTimeout(searchTimer);
      const query = input.value.trim();
      if (query.length < 2) {
        $('#search-results').innerHTML = '';
        return;
      }
      searchTimer = setTimeout(async () => {
        try {
          const results = await api(`/api/catalog?q=${encodeURIComponent(query)}`);
          $('#search-results').innerHTML = results.length ? results.map((movie) => `
            <button type="button" class="search-result" data-id="${escapeHtml(movie.item_id)}">
              <span><strong>${escapeHtml(movie.title)}</strong><small>${movie.release_year || 'Year unknown'} · ${escapeHtml(movie.genres.slice(0, 3).join(' / '))}</small></span>
              <span class="search-add">＋</span>
            </button>`).join('') : '<div class="search-empty">No matching movie found in this catalogue.</div>';
          $$('.search-result').forEach((button, index) => button.addEventListener('click', () => addMovie(results[index])));
        } catch (error) {
          $('#search-results').innerHTML = `<div class="search-empty">${escapeHtml(error.message)}</div>`;
        }
      }, 220);
    });
    document.addEventListener('click', (event) => {
      if (!event.target.closest('.search-wrap')) $('#search-results').innerHTML = '';
    });
  }

  function featuredEvents() {
    $$('.featured-movie').forEach((button) => button.addEventListener('click', () => {
      const movie = (bootstrap.featured || []).find((entry) => entry.item_id === button.dataset.id);
      if (movie) addMovie(movie);
    }));
  }

  function cardHtml(movie, index, mode) {
    const [tone, glow] = palettes[index % palettes.length];
    const initials = String(movie.title).split(/\s+/).slice(0, 2).map((word) => word[0]).join('').toUpperCase();
    const scoreBlock = mode === 'guest'
      ? `<div class="movie-score"><span>AVERAGE AUDIENCE RATING</span><strong>★ ${movie.avg_rating ? Number(movie.avg_rating).toFixed(2) : '—'} <small>/ 5</small></strong></div><div class="movie-count">${Number(movie.rating_count || 0).toLocaleString()} ratings</div>`
      : `<div class="movie-score"><span>YOUR PREDICTED LIKE</span><strong>${Math.round(movie.score)}<small>%</small></strong></div><div class="movie-count">${escapeHtml(movie.reason || 'Matches your taste profile')}</div>`;
    return `<article class="result-card">
      <div class="result-art" style="--tone:${tone};--glow:${glow}">
        <span class="art-topline">CINEMATCH <i>✦</i></span>
        <span class="art-monogram">${escapeHtml(initials)}</span>
        <span class="art-bottomline">${escapeHtml((movie.genres || []).slice(0, 2).join(' · ').toUpperCase() || 'FEATURE FILM')}</span>
      </div>
      <div class="result-card-body">
        <div class="result-card-title">${escapeHtml(movie.title)}</div>
        <div class="result-card-meta">${movie.release_year || 'Year unknown'} <span>·</span> MOVIE</div>
        <div class="result-genres">${escapeHtml((movie.genres || []).slice(0, 3).join(' / '))}</div>
        ${scoreBlock}
      </div>
    </article>`;
  }

  function renderResults(payload) {
    const guest = payload.mode === 'guest';
    $('#results-section').hidden = false;
    $('#results-eyebrow').textContent = guest ? 'GUEST MODE · AUDIENCE FAVOURITES' : 'YOUR PERSONALIZED LINE-UP';
    $('#results-title').textContent = guest ? 'The highest-rated movies, right now.' : `A line-up picked for ${payload.display_name || 'you'}.`;
    $('#results-subtitle').textContent = guest
      ? 'Movies ranked by audience rating, with rating counts used to add confidence.'
      : 'Ranked by the Random Forest model using your selected genres and favourite movies.';
    $('#results-mode').innerHTML = `<span class="mode-dot"></span> ${guest ? 'GUEST PICKS' : 'PERSONALIZED'}`;
    $('#results-footnote').textContent = guest
      ? "Guest picks use the active dataset's rating statistics. Demo ratings are synthetic unless you train with MovieLens."
      : 'Your selected movies are excluded. The percentage is a model prediction, not a guarantee.';
    $('#results-grid').innerHTML = payload.results?.length
      ? payload.results.map((movie, index) => cardHtml(movie, index, payload.mode)).join('')
      : '<div class="no-results">No recommendations are available yet. Try selecting different movies or genres.</div>';
    $('#results-section').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  async function makeRecommendations() {
    const name = $('#profile-name').value.trim();
    const genres = genreSelection();
    if (!name) return showMessage('Enter a profile name first.', true);
    if (!genres.length) return showMessage('Select at least one genre you enjoy.', true);
    if (selectedMovies.length < 3) return showMessage('Select at least 3 movies you already love.', true);

    const button = $('#recommend-button');
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Learning your taste…';
    showMessage('CineMatch is comparing your taste with the movie catalogue.');
    try {
      const payload = await api('/api/recommendations', {
        method: 'POST',
        body: JSON.stringify({
          display_name: name,
          favorite_genres: genres,
          liked_movie_ids: selectedMovies.map((movie) => movie.item_id)
        })
      });
      renderResults(payload);
      showMessage('Your profile is ready. Recommendations updated below.');
    } catch (error) {
      showMessage(error.message, true);
    } finally {
      button.disabled = false;
      button.innerHTML = 'Find my recommendations <span>→</span>';
    }
  }

  async function showGuestMode() {
    const buttons = [$('#guest-top'), $('#guest-bottom')];
    buttons.forEach((button) => { button.disabled = true; });
    try {
      const payload = await api('/api/guest');
      renderResults(payload);
    } catch (error) {
      showMessage(error.message, true);
    } finally {
      buttons.forEach((button) => { button.disabled = false; });
    }
  }

  function init() {
    $$('.genre-chip').forEach((button) => button.addEventListener('click', () => {
      button.classList.toggle('selected');
      updateCounts();
    }));
    featuredEvents();
    movieSearch();
    $('#recommend-button').addEventListener('click', makeRecommendations);
    $('#guest-top').addEventListener('click', showGuestMode);
    $('#guest-bottom').addEventListener('click', showGuestMode);
    $('#edit-profile').addEventListener('click', () => $('#setup').scrollIntoView({ behavior: 'smooth', block: 'start' }));
    renderSelected();
    updateCounts();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
