(() => {
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];
  const boot = window.CINEMATCH_BOOTSTRAP || {};
  let selected = [...(boot.selectedMovies || [])];
  let timer;
  const escapeHTML = (value) => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const genres = () => $$('.genre-chip.selected').map(b => b.dataset.genre);
  const message = (text, error=false) => { $('#validation-message').textContent = text; $('#validation-message').classList.toggle('error', error); };
  const update = () => {
    $('#genre-count').textContent = `${genres().length} selected`;
    $('#pick-count').textContent = `${selected.length} selected`;
    $('#selected-movies').innerHTML = selected.length ? selected.map(m => `<span class="selected-chip">${escapeHTML(m.title)} <button type="button" data-remove="${escapeHTML(m.item_id)}" aria-label="Remove ${escapeHTML(m.title)}">×</button></span>`).join('') : '<span class="muted">Your picks will appear here.</span>';
    $$('.featured-movie').forEach(b => { const active=selected.some(m=>m.item_id===b.dataset.id); b.classList.toggle('active',active); b.querySelector(':scope > b').textContent=active?'✓':'+'; });
  };
  const addMovie = movie => {
    if (!movie || selected.some(m=>m.item_id===movie.item_id) || selected.length>=12) return;
    selected.push(movie); update(); $('#movie-search').value=''; $('#search-results').innerHTML='';
    message('Movie added to your taste profile.');
  };
  const removeMovie = id => { selected=selected.filter(m=>m.item_id!==id); update(); };
  const api = async (url, options={}) => {
    const response=await fetch(url,{headers:{'Content-Type':'application/json'},...options});
    const data=await response.json(); if(!response.ok) throw new Error(data.error || 'Something went wrong.'); return data;
  };
  const showResults = data => {
    const guest=data.mode==='guest'; $('#results-section').hidden=false;
    $('#results-eyebrow').textContent=guest?'GUEST MODE · AUDIENCE FAVOURITES':'YOUR PERSONALIZED LINE-UP';
    $('#results-title').textContent=guest?'The highest-rated movies, right now.':`A line-up picked for ${data.display_name}.`;
    $('#results-subtitle').textContent=guest?'Ranked using audience ratings and rating counts.':'Ranked by the Random Forest model using your selected genres and favourite movies.';
    $('#results-mode').textContent=guest?'● GUEST PICKS':'● PERSONALIZED';
    $('#results-footnote').textContent=guest?'Guest rankings use the active dataset. Demo ratings are synthetic unless you train with MovieLens.':'Your selected movies are excluded. The percentage is a model score, not a guarantee.';
    const grid=$('#results-grid');
    grid.innerHTML=data.results.length?data.results.map((m,i)=>`<article class="result-card" style="--hue:${(i*47+24)%360}"><div class="result-art"><small>CINEMATCH ✦</small><b>${escapeHTML(m.title.split(/\s+/).slice(0,2).map(w=>w[0]).join('').toUpperCase())}</b><small>${escapeHTML((m.genres||[]).slice(0,2).join(' · ').toUpperCase()||'FEATURED FILM')}</small></div><div class="result-body"><h3>${escapeHTML(m.title)}</h3><small>${m.release_year||'Year unknown'} · MOVIE</small><p>${escapeHTML((m.genres||[]).slice(0,3).join(' / '))}</p><div class="score"><span>${guest?'AUDIENCE RATING':'PREDICTED LIKE'}</span><strong>${guest?(m.avg_rating?Number(m.avg_rating).toFixed(2)+'/5':'—'):Math.round(m.score)+'%'}</strong></div><small class="reason">${guest?`${Number(m.rating_count||0).toLocaleString()} ratings`:escapeHTML(m.reason||'Matches your taste')}</small></div></article>`).join(''):'<div class="no-results">No recommendations found.</div>';
    $('#results-section').scrollIntoView({behavior:'smooth',block:'start'});
  };
  const getGuest=async()=>{try{message('Loading top-rated movies…');showResults(await api('/api/guest'));}catch(e){message(e.message,true);}};
  $$('.genre-chip').forEach(b=>{if((boot.favoriteGenres||[]).includes(b.dataset.genre))b.classList.add('selected');b.addEventListener('click',()=>{b.classList.toggle('selected');update();});});
  $$('.featured-movie').forEach(b=>b.addEventListener('click',()=>{const m=(boot.featured||[]).find(x=>x.item_id===b.dataset.id);addMovie(m);}));
  $('#selected-movies').addEventListener('click',e=>{const b=e.target.closest('[data-remove]');if(b)removeMovie(b.dataset.remove);});
  $('#movie-search').addEventListener('input',()=>{clearTimeout(timer);const q=$('#movie-search').value.trim();if(q.length<2){$('#search-results').innerHTML='';return;}timer=setTimeout(async()=>{try{const rows=await api(`/api/catalog?q=${encodeURIComponent(q)}`);$('#search-results').innerHTML=rows.map((m,i)=>`<button class="search-row" type="button" data-index="${i}"><span><b>${escapeHTML(m.title)}</b><small>${m.release_year||'Year unknown'} · ${escapeHTML((m.genres||[]).slice(0,3).join(' / '))}</small></span><strong>+</strong></button>`).join('')||'<p class="empty-search">No titles found.</p>'; $$('.search-row').forEach((b,i)=>b.addEventListener('click',()=>addMovie(rows[i])));}catch(e){$('#search-results').textContent=e.message;}},220);});
  $('#recommend-button').addEventListener('click',async()=>{const name=$('#profile-name').value.trim();if(!name)return message('Enter a profile name to continue.',true);if(!genres().length)return message('Select at least one favourite genre.',true);if(selected.length<3)return message('Select at least 3 movies you like.',true);const b=$('#recommend-button');b.disabled=true;b.textContent='Finding your films…';try{showResults(await api('/api/recommendations',{method:'POST',body:JSON.stringify({display_name:name,favorite_genres:genres(),liked_movie_ids:selected.map(m=>m.item_id)})}));message('Your recommendations are ready.');}catch(e){message(e.message,true);}finally{b.disabled=false;b.textContent='Find my recommendations →';}});
  $('#guest-top').addEventListener('click',getGuest);$('#guest-bottom').addEventListener('click',getGuest);
  $('#edit-profile').addEventListener('click',()=>{$('#results-section').hidden=true;$('#setup').scrollIntoView({behavior:'smooth'});});
  update();
})();
