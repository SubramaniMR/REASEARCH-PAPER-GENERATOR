/**
 * ResearchGenie - Frontend Client Logic
 * Handles Authentication, Dynamic Topic Suggestions, IEEE Paper Generation & Exporting
 */

document.addEventListener('DOMContentLoaded', () => {
  // Global State
  const state = {
    user: null,
    subjects: [],
    currentPaper: null,
    isGenerating: false,
    useAi: true
  };

  // DOM Elements - Auth & Nav
  const authSection = document.getElementById('authSection');
  const dashboardSection = document.getElementById('dashboardSection');
  const userGreetingBlock = document.getElementById('userGreetingBlock');
  const authNavBlock = document.getElementById('authNavBlock');
  const navUsername = document.getElementById('navUsername');
  const dashUsername = document.getElementById('dashUsername');
  const userAvatarLetter = document.getElementById('userAvatarLetter');
  const logoutBtn = document.getElementById('logoutBtn');
  const navOpenLoginBtn = document.getElementById('navOpenLoginBtn');

  // Auth Form Elements
  const tabLogin = document.getElementById('tabLogin');
  const tabSignup = document.getElementById('tabSignup');
  const loginForm = document.getElementById('loginForm');
  const signupForm = document.getElementById('signupForm');
  const authAlert = document.getElementById('authAlert');
  const authSwitchPrompt = document.getElementById('authSwitchPrompt');
  const authSwitchLink = document.getElementById('authSwitchLink');
  const signupPassword = document.getElementById('signupPassword');
  const signupConfirmPassword = document.getElementById('signupConfirmPassword');
  const pwMatchHint = document.getElementById('pwMatchHint');

  // Generator & Studio Elements
  const paperForm = document.getElementById('paperForm');
  const author1Input = document.getElementById('author1Input');
  const author2Input = document.getElementById('author2Input');
  const author1InstituteInput = document.getElementById('author1InstituteInput');
  const author1LocationInput = document.getElementById('author1LocationInput');
  const author2InstituteInput = document.getElementById('author2InstituteInput');
  const author2LocationInput = document.getElementById('author2LocationInput');
  const author1EmailInput = document.getElementById('author1EmailInput');
  const author2EmailInput = document.getElementById('author2EmailInput');
  const subjectSelect = document.getElementById('subjectSelect');
  const topicInput = document.getElementById('topicInput');
  const suggestedTopicsList = document.getElementById('suggestedTopicsList');
  const modeAiBtn = document.getElementById('modeAiBtn');
  const modeRuleBtn = document.getElementById('modeRuleBtn');
  const modeHelperText = document.getElementById('modeHelperText');
  const generationModeHelper = document.getElementById('generationModeHelper');
  const generateBtn = document.getElementById('generateBtn');
  const generationProgressCard = document.getElementById('generationProgressCard');
  const progressStatusTitle = document.getElementById('progressStatusTitle');
  const progressStatusDesc = document.getElementById('progressStatusDesc');
  const progressBarFill = document.getElementById('progressBarFill');
  const engineStatusTag = document.getElementById('engineStatusTag');
  const engineName = document.getElementById('engineName');

  // Paper Preview Elements
  const emptyPreviewPlaceholder = document.getElementById('emptyPreviewPlaceholder');
  const ieeePaperContainer = document.getElementById('ieeePaperContainer');
  const paperTitle = document.getElementById('paperTitle');
  const paperAuthorsGrid = document.getElementById('paperAuthorsGrid');
  const paperAbstractText = document.getElementById('paperAbstractText');
  const paperKeywordsList = document.getElementById('paperKeywordsList');
  const paperBodyColumns = document.getElementById('paperBodyColumns');
  const paperReferencesList = document.getElementById('paperReferencesList');
  const referencesVerificationNote = document.getElementById('referencesVerificationNote');
  const previewLanguageBadge = document.getElementById('previewLanguageBadge');
  const previewEngineBadge = document.getElementById('previewEngineBadge');
  const sheetEngineBadge = document.getElementById('sheetEngineBadge');
  const referencesHeading = document.getElementById('referencesHeading');
  const abstractRuninHeader = document.getElementById('abstractRuninHeader');
  const keywordsRuninHeader = document.getElementById('keywordsRuninHeader');

  // Toolbar Action Buttons
  const checkOriginalityBtn = document.getElementById('checkOriginalityBtn');
  const printPdfBtn = document.getElementById('printPdfBtn');
  const copyFullTextBtn = document.getElementById('copyFullTextBtn');
  const exportLatexBtn = document.getElementById('exportLatexBtn');

  // Originality Report Elements
  const originalityReportCard = document.getElementById('originalityReportCard');
  const originalityStatusBadge = document.getElementById('originalityStatusBadge');
  const originalityStatusText = document.getElementById('originalityStatusText');
  const similarityScoreVal = document.getElementById('similarityScoreVal');
  const originalityScoreVal = document.getElementById('originalityScoreVal');
  const corpusSizeVal = document.getElementById('corpusSizeVal');
  const originalityProgressFill = document.getElementById('originalityProgressFill');
  const originalityMessageBox = document.getElementById('originalityMessageBox');
  const originalityMessageText = document.getElementById('originalityMessageText');

  // ================= 1. INITIALIZATION ================= //

  async function init() {
    // Restore persisted generation mode preference (default: AI mode ON)
    const savedMode = localStorage.getItem('rg_use_ai');
    if (savedMode !== null) {
      state.useAi = (savedMode === 'true');
    }
    setGenerationMode(state.useAi, false);

    setupEventListeners();
    await checkAuthStatus();
    await loadSubjects();
  }

  // ================= 2. AUTHENTICATION LOGIC ================= //

  async function checkAuthStatus() {
    try {
      const res = await fetch('/api/auth/me');
      const data = await res.json();
      if (data.authenticated && data.user) {
        setUserSession(data.user);
      } else {
        clearUserSession();
      }
    } catch (err) {
      console.warn('Could not check auth session:', err);
      clearUserSession();
    }
  }

  function setUserSession(user) {
    state.user = user;

    // Update navigation UI
    navUsername.textContent = user.username;
    dashUsername.textContent = user.username;
    userAvatarLetter.textContent = (user.username || 'U').charAt(0).toUpperCase();

    // Default primary author to logged-in user name
    if (!author1Input.value.trim()) {
      author1Input.value = user.username;
    }

    // Toggle views
    authSection.classList.add('hidden');
    dashboardSection.classList.remove('hidden');
    userGreetingBlock.classList.remove('hidden');
    authNavBlock.classList.add('hidden');
  }

  function clearUserSession() {
    state.user = null;
    authSection.classList.remove('hidden');
    dashboardSection.classList.add('hidden');
    userGreetingBlock.classList.add('hidden');
    authNavBlock.classList.remove('hidden');
  }

  function switchAuthTab(tab) {
    clearAuthAlert();
    if (tab === 'login') {
      tabLogin.classList.add('active');
      tabSignup.classList.remove('active');
      loginForm.classList.remove('hidden');
      signupForm.classList.add('hidden');
      authSwitchPrompt.innerHTML = `Don't have an account? <a href="#" id="authSwitchLink">Create one now</a>`;
    } else {
      tabSignup.classList.add('active');
      tabLogin.classList.remove('active');
      signupForm.classList.remove('hidden');
      loginForm.classList.add('hidden');
      authSwitchPrompt.innerHTML = `Already have an account? <a href="#" id="authSwitchLink">Sign in here</a>`;
    }

    // Re-bind dynamic switch link
    document.getElementById('authSwitchLink').addEventListener('click', (e) => {
      e.preventDefault();
      switchAuthTab(tab === 'login' ? 'signup' : 'login');
    });
  }

  function showAuthAlert(message, type = 'error') {
    authAlert.textContent = message;
    authAlert.className = `alert-box alert-${type}`;
    authAlert.classList.remove('hidden');
  }

  function clearAuthAlert() {
    authAlert.textContent = '';
    authAlert.classList.add('hidden');
  }

  // Handle Login Submit
  async function handleLogin(e) {
    e.preventDefault();
    clearAuthAlert();
    const submitBtn = document.getElementById('loginSubmitBtn');
    const identifier = document.getElementById('loginIdentifier').value.trim();
    const password = document.getElementById('loginPassword').value;

    if (!identifier || !password) {
      showAuthAlert('Please fill in all fields.');
      return;
    }

    setBtnLoading(submitBtn, true, 'Signing In...');

    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ identifier, password })
      });
      const data = await res.json();

      if (res.ok && data.success) {
        showToast(data.message || 'Login successful!', 'success');
        setUserSession(data.user);
        loginForm.reset();
      } else {
        showAuthAlert(data.message || 'Login failed. Please check your credentials.');
      }
    } catch (err) {
      showAuthAlert('Network error during login. Please try again.');
    } finally {
      setBtnLoading(submitBtn, false, 'Sign In', '<i class="fa-solid fa-arrow-right"></i>');
    }
  }

  // Handle Signup Submit
  async function handleSignup(e) {
    e.preventDefault();
    clearAuthAlert();
    const submitBtn = document.getElementById('signupSubmitBtn');
    const username = document.getElementById('signupUsername').value.trim();
    const email = document.getElementById('signupEmail').value.trim();
    const password = signupPassword.value;
    const confirmPassword = signupConfirmPassword.value;

    if (!username || !email || !password || !confirmPassword) {
      showAuthAlert('Please fill in all fields.');
      return;
    }

    if (password !== confirmPassword) {
      showAuthAlert('Passwords do not match.');
      return;
    }

    if (password.length < 6) {
      showAuthAlert('Password must be at least 6 characters.');
      return;
    }

    setBtnLoading(submitBtn, true, 'Creating Account...');

    try {
      const res = await fetch('/api/auth/signup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, email, password, confirmPassword })
      });
      const data = await res.json();

      if (res.ok && data.success) {
        showToast(data.message || 'Registration successful!', 'success');
        setUserSession(data.user);
        signupForm.reset();
        pwMatchHint.textContent = '';
      } else {
        showAuthAlert(data.message || 'Signup failed.');
      }
    } catch (err) {
      showAuthAlert('Network error during registration. Please try again.');
    } finally {
      setBtnLoading(submitBtn, false, 'Create Account', '<i class="fa-solid fa-check"></i>');
    }
  }

  // Handle Logout
  async function handleLogout() {
    try {
      await fetch('/api/auth/logout', { method: 'POST' });
      showToast('You have been logged out.', 'info');
      clearUserSession();
    } catch (err) {
      clearUserSession();
    }
  }

  // ================= 3. SUBJECTS & TOPIC SUGGESTIONS ================= //

  async function loadSubjects() {
    try {
      const res = await fetch('/api/subjects');
      const data = await res.json();
      if (data.success && Array.isArray(data.subjects)) {
        state.subjects = data.subjects;
        populateSubjectSelect(data.subjects);
        updateTopicSuggestions();
      }
    } catch (err) {
      console.error('Failed to load subjects:', err);
    }
  }

  function populateSubjectSelect(subjects) {
    subjectSelect.innerHTML = '';
    const emptyOpt = document.createElement('option');
    emptyOpt.value = '';
    emptyOpt.textContent = 'None (type any topic or project name)';
    subjectSelect.appendChild(emptyOpt);
    subjects.forEach(sub => {
    const opt = document.createElement('option');
    opt.value = sub.name;
    opt.textContent = sub.id === 'kannada' ? `${sub.name} (ಕನ್ನಡ)` : sub.name;
    opt.dataset.placeholder = sub.placeholder || '';
    opt.dataset.id = sub.id;
    subjectSelect.appendChild(opt);
    });
  }

  function updateTopicSuggestions() {
    const selectedSubName = subjectSelect.value;

    // Subject = None: no suggestions, just a general placeholder
    if (!selectedSubName) {
      topicInput.placeholder = 'e.g., Fraud Detection, Automatic Question Paper Generator...';
      suggestedTopicsList.innerHTML = '';
      previewLanguageBadge.textContent = 'English (IEEE)';
      return;
    }

    const currentSubjectObj = state.subjects.find(s => s.name === selectedSubName) || state.subjects[0];
    if (!currentSubjectObj) return;

    // Update dynamic watermark placeholder
    topicInput.placeholder = currentSubjectObj.placeholder || 'Enter your research topic...';

    // Render clickable suggestion pills
    suggestedTopicsList.innerHTML = '';
    const topics = currentSubjectObj.suggested_topics || [];

    topics.forEach(topicText => {
      const pill = document.createElement('button');
      pill.type = 'button';
      pill.className = 'topic-pill';
      pill.textContent = topicText;
      pill.addEventListener('click', () => {
        topicInput.value = topicText;
        topicInput.focus();
        showToast('Topic suggestion applied!', 'info');
      });
      suggestedTopicsList.appendChild(pill);
    });

    // Update language badge preview
    const isKannada = currentSubjectObj.id === 'kannada' || selectedSubName.toLowerCase().includes('kannada');
    previewLanguageBadge.textContent = isKannada ? 'ಕನ್ನಡ (Kannada)' : 'English (IEEE)';
  }

  // ================= 3.5 GENERATION MODE SELECTOR ================= //

  function setGenerationMode(useAi, persist = true) {
    state.useAi = Boolean(useAi);
    if (persist) {
      localStorage.setItem('rg_use_ai', String(state.useAi));
    }

    if (modeAiBtn && modeRuleBtn && modeHelperText && generationModeHelper) {
      if (state.useAi) {
        modeAiBtn.classList.add('active');
        modeAiBtn.setAttribute('aria-checked', 'true');
        modeRuleBtn.classList.remove('active');
        modeRuleBtn.setAttribute('aria-checked', 'false');

        generationModeHelper.classList.remove('rule-mode');
        modeHelperText.textContent = 'Uses a language model API to generate original content — requires internet and API quota.';
      } else {
        modeRuleBtn.classList.add('active');
        modeRuleBtn.setAttribute('aria-checked', 'true');
        modeAiBtn.classList.remove('active');
        modeAiBtn.setAttribute('aria-checked', 'false');

        generationModeHelper.classList.add('rule-mode');
        modeHelperText.textContent = 'Uses a built-in template engine — works offline, faster, but more structured/formulaic output.';
      }
    }
  }

  // ================= 4. PAPER GENERATION ================= //

  async function handleGeneratePaper(e) {
    e.preventDefault();
    if (state.isGenerating) return;

    const author1 = author1Input.value.trim();
    const author2 = author2Input.value.trim();
    const author1Institute = author1InstituteInput.value.trim();
    const author1Location = author1LocationInput.value.trim();
    const author2Institute = author2InstituteInput.value.trim();
    const author2Location = author2LocationInput.value.trim();
    const author1Email = author1EmailInput.value.trim();
    const author2Email = author2EmailInput.value.trim();
    const subject = subjectSelect.value;
    const topic = topicInput.value.trim();

    if (!topic) {
      showToast('Please enter or select a research topic.', 'error');
      topicInput.focus();
      return;
    }

    state.isGenerating = true;
    toggleGenerationProgress(true);

    // Multi-step animated progress simulation tailored to mode
    const progressTimeline = state.useAi ? [
      { pct: 25, title: 'Connecting to AI Language Model...', desc: 'Structuring Title, Authors & Abstract frontmatter...' },
      { pct: 55, title: 'Synthesizing Literature, Methodology & Results...', desc: 'Drafting Section I through Section VI in IEEE academic tone...' },
      { pct: 85, title: 'Compiling Citations & References...', desc: 'Numbering IEEE bibliographic entries [1] to [10]...' },
      { pct: 98, title: 'Rendering Two-Column Layout...', desc: 'Finalizing typographic alignment and styles...' }
    ] : [
      { pct: 25, title: 'Executing Rule-Based Template Engine...', desc: 'Applying discipline templates & terminology grounding...' },
      { pct: 55, title: 'Structuring IEEE Sections & Subsections...', desc: 'Drafting Section I through Section VI in IEEE standard...' },
      { pct: 85, title: 'Compiling Bibliographic References...', desc: 'Numbering IEEE bibliographic entries [1] to [10]...' },
      { pct: 98, title: 'Rendering Two-Column Layout...', desc: 'Finalizing typographic alignment and styles...' }
    ];

    let stepIdx = 0;
    const progressInterval = setInterval(() => {
      if (stepIdx < progressTimeline.length) {
        const step = progressTimeline[stepIdx];
        progressBarFill.style.width = `${step.pct}%`;
        progressStatusTitle.textContent = step.title;
        progressStatusDesc.textContent = step.desc;
        stepIdx++;
      }
    }, 450);

    try {
      const res = await fetch('/api/generate-paper', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          author1,
          author2,
          author1_institute: author1Institute,
          author1_location: author1Location,
          author2_institute: author2Institute,
          author2_location: author2Location,
          author1_email: author1Email,
          author2_email: author2Email,
          subject,
          topic,
          use_ai: state.useAi
        })
      });
      const data = await res.json();

      clearInterval(progressInterval);
      progressBarFill.style.width = '100%';

      if (res.ok && data.success && data.paper) {
        state.currentPaper = data.paper;
        renderIeeePaper(data.paper, subject);
        showToast('IEEE Research Paper generated successfully!', 'success');

        // Scroll smoothly to preview
        document.querySelector('.preview-panel').scrollIntoView({ behavior: 'smooth' });
      } else {
        showToast(data.message || 'Failed to generate research paper.', 'error');
      }
    } catch (err) {
      clearInterval(progressInterval);
      showToast('Network error during paper generation. Please retry.', 'error');
    } finally {
      state.isGenerating = false;
      setTimeout(() => {
        toggleGenerationProgress(false);
      }, 500);
    }
  }

  function toggleGenerationProgress(show) {
    if (show) {
      generationProgressCard.classList.remove('hidden');
      generateBtn.disabled = true;
      generateBtn.querySelector('.btn-text').textContent = 'Generating Paper...';
    } else {
      generationProgressCard.classList.add('hidden');
      generateBtn.disabled = false;
      generateBtn.querySelector('.btn-text').textContent = 'Generate Research Paper';
    }
  }

  // ================= 5. RENDER IEEE PAPER ================= //

  function renderIeeePaper(paper, subject) {
      const usedSubject = subject || paper.subject || '';
      const isKannada = usedSubject.toLowerCase().includes('kannada') ||
      (paper.generator_engine && paper.generator_engine.toLowerCase().includes('kannada'));

    // Apply language mode class
    if (isKannada) {
      ieeePaperContainer.classList.add('kannada-mode');
      previewLanguageBadge.textContent = 'ಕನ್ನಡ (Kannada)';
      abstractRuninHeader.textContent = 'ಸಾರಾಂಶ— ';
      keywordsRuninHeader.textContent = 'ಮುಖ್ಯ ಪದಗಳು— ';
      referencesHeading.textContent = 'ಉಲ್ಲೇಖಗಳು (REFERENCES)';
    } else {
      ieeePaperContainer.classList.remove('kannada-mode');
      previewLanguageBadge.textContent = 'English (IEEE)';
      abstractRuninHeader.textContent = 'Abstract— ';
      keywordsRuninHeader.textContent = 'Keywords— ';
      referencesHeading.textContent = 'REFERENCES';
    }

    // Engine Badges (Toolbar & Paper Sheet) & Generation Note Update
    const isAiEngine = (paper.engine_used === 'api') ||
      (paper.generator_engine && paper.generator_engine.toLowerCase().includes('llm'));

    const badgeText = isAiEngine ? 'Generated via AI' : 'Generated via Rule-Based Engine';
    const badgeIcon = isAiEngine ? '<i class="fa-solid fa-wand-magic-sparkles"></i>' : '<i class="fa-solid fa-gears"></i>';

    if (paper.generator_engine) {
      engineName.textContent = paper.generator_engine;
      if (paper.generation_note) {
        engineName.title = paper.generation_note;
        if (engineStatusTag) {
          engineStatusTag.title = paper.generation_note;
        }
      }
    }

    if (previewEngineBadge) {
      previewEngineBadge.classList.remove('hidden');
      if (isAiEngine) {
        previewEngineBadge.classList.remove('fallback-mode');
        previewEngineBadge.classList.add('api-mode');
      } else {
        previewEngineBadge.classList.remove('api-mode');
        previewEngineBadge.classList.add('fallback-mode');
      }
      previewEngineBadge.innerHTML = `${badgeIcon} <span>${badgeText}</span>`;
      if (paper.generation_note) {
        previewEngineBadge.title = paper.generation_note;
      }
    }

    if (sheetEngineBadge) {
      sheetEngineBadge.classList.remove('hidden');
      if (isAiEngine) {
        sheetEngineBadge.classList.remove('fallback-mode');
        sheetEngineBadge.classList.add('api-mode');
      } else {
        sheetEngineBadge.classList.remove('api-mode');
        sheetEngineBadge.classList.add('fallback-mode');
      }
      sheetEngineBadge.innerHTML = `${badgeIcon} <span>${badgeText}</span>`;
      if (paper.generation_note) {
        sheetEngineBadge.title = paper.generation_note;
      }
    }

    // 1. Title
    paperTitle.textContent = paper.title || 'Untitled Research Paper';

    // 2. Authors
    paperAuthorsGrid.innerHTML = '';
    const authors = paper.authors || [];
    authors.forEach(auth => {
      const col = document.createElement('div');
      col.className = 'ieee-author-col';
      col.innerHTML = `
        <div class="ieee-author-name">${escapeHtml(auth.name)}</div>
        <div class="ieee-author-affil">${escapeHtml(auth.affiliation || '')}</div>
        <div class="ieee-author-loc">${escapeHtml(auth.city_country || '')}</div>
        <div class="ieee-author-email">${escapeHtml(auth.email || '')}</div>
      `;
      paperAuthorsGrid.appendChild(col);
    });

    // 3. Abstract & Keywords
    paperAbstractText.textContent = paper.abstract || '';

    if (Array.isArray(paper.keywords)) {
      paperKeywordsList.textContent = paper.keywords.join(', ');
    } else {
      paperKeywordsList.textContent = paper.keywords || '';
    }

    // 4. Two-Column Body Sections
    paperBodyColumns.innerHTML = '';
    const sections = paper.sections || [];

    // Destroy previous Chart.js instance to prevent canvas re-use errors
    if (window.activePaperChart) {
      try {
        window.activePaperChart.destroy();
      } catch (e) {
        console.warn('Error destroying existing chart instance:', e);
      }
      window.activePaperChart = null;
    }

    sections.forEach(sec => {
      const secDiv = document.createElement('section');
      secDiv.className = 'ieee-section';

      const headingEl = document.createElement('h2');
      headingEl.className = 'ieee-section-heading';
      headingEl.textContent = `${sec.number ? sec.number + '. ' : ''}${sec.heading}`;
      secDiv.appendChild(headingEl);

      const paragraphs = Array.isArray(sec.paragraphs) ? sec.paragraphs : [sec.paragraphs || ''];

      // Render first half of paragraphs
      paragraphs.forEach((pText, pIdx) => {
        const p = document.createElement('p');
        p.className = 'ieee-paragraph';
        p.textContent = pText;
        secDiv.appendChild(p);

        // Position visual after the 2nd paragraph if multiple paragraphs, or at the end
        if (sec.visual && pIdx === Math.min(1, paragraphs.length - 1)) {
          renderVisualBlock(secDiv, sec.visual);
        }
      });

      // If section had only 1 paragraph or wasn't rendered yet
      if (sec.visual && paragraphs.length < 2 && !secDiv.querySelector('.ieee-visual-container')) {
        renderVisualBlock(secDiv, sec.visual);
      }

      paperBodyColumns.appendChild(secDiv);
    });

    // 5. References List & Verification Note
    if (referencesVerificationNote) {
      if (paper.references_verified) {
        const sourceName = paper.references_source || 'Academic Database';
        referencesVerificationNote.textContent = `References retrieved from ${sourceName}. Verify details before citing.`;
        referencesVerificationNote.className = 'references-verification-note verified';
        referencesVerificationNote.classList.remove('hidden');
      } else {
        referencesVerificationNote.textContent = 'References are AI-generated and may not exist. Verify each one before use.';
        referencesVerificationNote.className = 'references-verification-note unverified';
        referencesVerificationNote.classList.remove('hidden');
      }
    }

    paperReferencesList.innerHTML = '';
    const references = paper.references || [];
    references.forEach(ref => {
      const li = document.createElement('li');
      li.className = 'ieee-reference-item';
      li.textContent = ref;
      paperReferencesList.appendChild(li);
    });

    // Update Timestamp
    document.getElementById('paperGeneratedTimestamp').textContent = `Generated: ${new Date().toLocaleDateString()} ${new Date().toLocaleTimeString()}`;

    // Swap empty placeholder with rendered paper
    emptyPreviewPlaceholder.classList.add('hidden');
    ieeePaperContainer.classList.remove('hidden');

    // Enable toolbar buttons
    if (checkOriginalityBtn) checkOriginalityBtn.disabled = false;
    printPdfBtn.disabled = false;
    copyFullTextBtn.disabled = false;
    exportLatexBtn.disabled = false;

    // Reset originality card for fresh paper
    if (originalityReportCard) {
      originalityReportCard.classList.add('hidden');
    }
  }

  // ================= 5.5 IEEE VISUALIZATION HELPER ================= //

  function renderVisualBlock(container, visual) {
    if (!visual || !container) return;

    if (visual.type === 'chart') {
      const chartWrap = document.createElement('div');
      chartWrap.className = 'ieee-visual-container ieee-chart-container';

      const canvasWrap = document.createElement('div');
      canvasWrap.className = 'ieee-chart-canvas-wrap';

      const canvas = document.createElement('canvas');
      canvas.id = 'ieeeResultsChart';
      canvas.setAttribute('role', 'img');
      canvas.setAttribute('aria-label', visual.caption || 'Comparative Performance Chart');
      canvasWrap.appendChild(canvas);
      chartWrap.appendChild(canvasWrap);

      // Figure caption goes BELOW per IEEE convention
      const figCaption = document.createElement('figcaption');
      figCaption.className = 'ieee-figure-caption';
      figCaption.textContent = visual.caption || 'Fig. 1. Quantitative benchmark performance across evaluated methods.';
      chartWrap.appendChild(figCaption);

      container.appendChild(chartWrap);

      // Render chart after DOM attach
      setTimeout(() => {
        initChartJsVisual(canvas, visual, chartWrap);
      }, 50);

    } else if (visual.type === 'table') {
      const tableWrap = document.createElement('div');
      tableWrap.className = 'ieee-visual-container ieee-table-container';

      // Table caption goes ABOVE per IEEE convention
      const tableCaption = document.createElement('div');
      tableCaption.className = 'ieee-table-caption';
      tableCaption.textContent = visual.caption || `${visual.table_number || 'TABLE I'}. COMPARATIVE EVALUATION SUMMARY`;
      tableWrap.appendChild(tableCaption);

      const tableBox = document.createElement('div');
      tableBox.className = 'ieee-table-wrap';

      const table = document.createElement('table');
      table.className = 'ieee-results-table';

      if (Array.isArray(visual.headers) && visual.headers.length > 0) {
        const thead = document.createElement('thead');
        const tr = document.createElement('tr');
        visual.headers.forEach(h => {
          const th = document.createElement('th');
          th.textContent = h;
          tr.appendChild(th);
        });
        thead.appendChild(tr);
        table.appendChild(thead);
      }

      if (Array.isArray(visual.rows) && visual.rows.length > 0) {
        const tbody = document.createElement('tbody');
        visual.rows.forEach(row => {
          const tr = document.createElement('tr');
          row.forEach(cell => {
            const td = document.createElement('td');
            td.textContent = cell;
            tr.appendChild(td);
          });
          tbody.appendChild(tr);
        });
        table.appendChild(tbody);
      }

      tableBox.appendChild(table);
      tableWrap.appendChild(tableBox);
      container.appendChild(tableWrap);
    }
  }

  function initChartJsVisual(canvas, visual, chartContainer) {
    if (!canvas) return;

    // If Chart.js CDN is unavailable (e.g. offline environment), fallback to IEEE table representation
    if (typeof Chart === 'undefined') {
      if (chartContainer) {
        chartContainer.innerHTML = '';
        const tableCaption = document.createElement('div');
        tableCaption.className = 'ieee-table-caption';
        tableCaption.textContent = (visual.caption || 'TABLE I. COMPARATIVE PERFORMANCE SUMMARY').replace(/^Fig\.\s*\d+\.\s*/i, 'TABLE I. ');
        chartContainer.appendChild(tableCaption);

        const tableBox = document.createElement('div');
        tableBox.className = 'ieee-table-wrap';

        const table = document.createElement('table');
        table.className = 'ieee-results-table';
        const thead = document.createElement('thead');
        thead.innerHTML = `<tr><th>Evaluated Approach / Metric</th><th>Observed Value</th><th>Status</th></tr>`;
        table.appendChild(thead);

        const tbody = document.createElement('tbody');
        (visual.labels || []).forEach((lbl, idx) => {
          const tr = document.createElement('tr');
          tr.innerHTML = `<td>${escapeHtml(lbl)}</td><td>${visual.values[idx] || 0}${visual.unit || '%'}</td><td>Validated</td>`;
          tbody.appendChild(tr);
        });
        table.appendChild(tbody);
        tableBox.appendChild(table);
        chartContainer.appendChild(tableBox);
      }
      return;
    }

    if (window.activePaperChart) {
      try {
        window.activePaperChart.destroy();
      } catch (e) { }
      window.activePaperChart = null;
    }

    const ctx = canvas.getContext('2d');
    const labels = visual.labels || [];
    const values = visual.values || [];
    const palette = visual.palette || ['#2c3e50', '#7f8c8d', '#4a6b82', '#8c5847'];

    const bgColors = labels.map((_, idx) => palette[idx % palette.length]);
    const maxVal = Math.max(...values, 10);
    const suggestedMax = Math.min(100, Math.ceil(maxVal * 1.12));

    try {
      window.activePaperChart = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: labels,
          datasets: [{
            label: visual.metric_label || 'Observed Metric (%)',
            data: values,
            backgroundColor: bgColors,
            borderColor: bgColors,
            borderWidth: 1,
            borderRadius: 2,
            barPercentage: 0.62,
            categoryPercentage: 0.8
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: {
            duration: 400
          },
          plugins: {
            legend: {
              display: false
            },
            tooltip: {
              backgroundColor: '#1e293b',
              titleFont: { family: "'Crimson Pro', 'Times New Roman', serif", size: 12 },
              bodyFont: { family: "'Inter', sans-serif", size: 11 },
              padding: 8,
              cornerRadius: 4,
              callbacks: {
                label: (item) => ` ${item.dataset.label}: ${item.raw}${visual.unit || '%'}`
              }
            }
          },
          scales: {
            x: {
              grid: {
                display: false
              },
              ticks: {
                font: {
                  family: "'Crimson Pro', 'Times New Roman', serif",
                  size: 9
                },
                color: '#222222',
                maxRotation: 20,
                minRotation: 0,
                autoSkip: false
              }
            },
            y: {
              beginAtZero: true,
              suggestedMax: suggestedMax,
              grid: {
                color: 'rgba(0, 0, 0, 0.07)'
              },
              ticks: {
                font: {
                  family: "'Crimson Pro', 'Times New Roman', serif",
                  size: 9
                },
                color: '#333333',
                callback: (val) => `${val}${visual.unit || '%'}`
              },
              title: {
                display: true,
                text: visual.metric_label || 'Metric Value (%)',
                font: {
                  family: "'Crimson Pro', 'Times New Roman', serif",
                  size: 9.5,
                  weight: '600'
                },
                color: '#222222'
              }
            }
          }
        }
      });
    } catch (chartErr) {
      console.warn('Could not initialize Chart.js canvas:', chartErr);
    }
  }

  // ================= 6. EXPORT / UTILITY ACTIONS ================= //

  function handlePrintPdf() {
    if (!state.currentPaper) return;
    window.print();
  }

  function handleCopyFullText() {
    if (!state.currentPaper) return;
    const paper = state.currentPaper;

    let fullText = `${paper.title}\n\n`;

    // Authors
    (paper.authors || []).forEach(a => {
      fullText += `${a.name} (${a.affiliation}, ${a.city_country} - ${a.email})\n`;
    });

    fullText += `\nAbstract: ${paper.abstract}\n\n`;
    fullText += `Keywords: ${Array.isArray(paper.keywords) ? paper.keywords.join(', ') : paper.keywords}\n\n`;

    // Sections
    (paper.sections || []).forEach(s => {
      fullText += `\n${s.number}. ${s.heading}\n`;
      (s.paragraphs || []).forEach(p => {
        fullText += `${p}\n\n`;
      });
      if (s.visual) {
        if (s.visual.type === 'chart') {
          fullText += `[${s.visual.caption}]\n`;
          (s.visual.labels || []).forEach((lbl, idx) => {
            fullText += `  * ${lbl}: ${s.visual.values[idx]}${s.visual.unit || '%'}\n`;
          });
          fullText += `\n`;
        } else if (s.visual.type === 'table') {
          fullText += `[${s.visual.caption}]\n`;
          if (s.visual.headers) {
            fullText += `| ${s.visual.headers.join(' | ')} |\n`;
          }
          (s.visual.rows || []).forEach(row => {
            fullText += `| ${row.join(' | ')} |\n`;
          });
          fullText += `\n`;
        }
      }
    });

    // References
    fullText += `\nREFERENCES\n`;
    (paper.references || []).forEach(r => {
      fullText += `${r}\n`;
    });

    navigator.clipboard.writeText(fullText).then(() => {
      showToast('Full IEEE paper copied to clipboard!', 'success');
    }).catch(() => {
      showToast('Could not copy to clipboard.', 'error');
    });
  }

  function handleExportLatex() {
    if (!state.currentPaper) return;
    const p = state.currentPaper;

    const authorBlocks = (p.authors || []).map((a, idx) =>
      `\\IEEEauthorblockN{${a.name}}\n\\IEEEauthorblockA{\\textit{${a.affiliation}}\\\\\n${a.city_country}\\\\\n${a.email}}`
    ).join('\n\\and\n');

    let latexCode = `\\documentclass[conference]{IEEEtran}
\\IEEEoverridecommandlockouts
\\usepackage{cite}
\\usepackage{amsmath,amssymb,amsfonts}
\\usepackage{algorithmic}
\\usepackage{graphicx}
\\usepackage{textcomp}
\\usepackage{xcolor}

\\begin{document}

\\title{${escapeLatex(p.title)}}

\\author{
${authorBlocks}
}

\\maketitle

\\begin{abstract}
${escapeLatex(p.abstract)}
\\end{abstract}

\\begin{IEEEkeywords}
${escapeLatex(Array.isArray(p.keywords) ? p.keywords.join(', ') : p.keywords)}
\\end{IEEEkeywords}

`;

    (p.sections || []).forEach(s => {
      latexCode += `\\section{${escapeLatex(s.heading)}}\n`;
      (s.paragraphs || []).forEach(para => {
        latexCode += `${escapeLatex(para)}\n\n`;
      });
      if (s.visual) {
        if (s.visual.type === 'chart') {
          latexCode += `\\begin{figure}[htbp]\n\\centering\n% Extracted chart metrics: ${escapeLatex((s.visual.labels || []).map((l, i) => `${l}: ${s.visual.values[i]}${s.visual.unit || '%'}`).join(', '))}\n\\fbox{\\parbox{0.9\\linewidth}{\\centering\\textbf{${escapeLatex(s.visual.title)}}\\\\ [0.4em] ${escapeLatex((s.visual.labels || []).map((l, i) => `\\textit{${l}}: ${s.visual.values[i]}${s.visual.unit || '%'}`).join(' \\quad '))}}}\n\\caption{${escapeLatex((s.visual.caption || '').replace(/^Fig\.\s*\d+\.\s*/i, ''))}}\n\\label{fig:results}\n\\end{figure}\n\n`;
        } else if (s.visual.type === 'table') {
          const colAlign = 'c'.repeat((s.visual.headers || []).length || 4);
          latexCode += `\\begin{table}[htbp]\n\\caption{${escapeLatex((s.visual.caption || '').replace(/^TABLE\s*[I|V|X]+\.\s*/i, ''))}}\n\\begin{center}\n\\begin{tabular}{|${colAlign.split('').join('|')}|}\n\\hline\n${(s.visual.headers || []).map(escapeLatex).join(' & ')} \\\\\n\\hline\n${(s.visual.rows || []).map(r => r.map(escapeLatex).join(' & ') + ' \\\\\\hline').join('\n')}\n\\end{tabular}\n\\end{center}\n\\end{table}\n\n`;
        }
      }
    });

    latexCode += `\\begin{thebibliography}{00}\n`;
    (p.references || []).forEach((ref, idx) => {
      latexCode += `\\bibitem{b${idx + 1}} ${escapeLatex(ref.replace(/^\[\d+\]\s*/, ''))}\n`;
    });
    latexCode += `\\end{thebibliography}\n\n\\end{document}`;

    // Trigger file download
    const blob = new Blob([latexCode], { type: 'text/x-tex;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${(p.title || 'research_paper').replace(/[^a-zA-Z0-9]/g, '_').substring(0, 30)}.tex`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);

    showToast('LaTeX source file (.tex) downloaded!', 'success');
  }

  // ================= 6.5 ORIGINALITY & PLAGIARISM ACTIONS ================= //

  async function handleCheckOriginality() {
    if (!state.currentPaper) {
      showToast('Please generate a research paper first.', 'info');
      return;
    }

    setBtnLoading(checkOriginalityBtn, true, 'Checking...');

    try {
      const res = await fetch('/api/check-plagiarism', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          paper: state.currentPaper,
          paper_id: state.currentPaper.paper_id || null
        })
      });

      const data = await res.json();
      if (res.ok && data.success) {
        similarityScoreVal.textContent = `${data.similarity_score}%`;
        originalityScoreVal.textContent = `${data.originality_score}%`;
        corpusSizeVal.textContent = `${data.corpus_size} Paper${data.corpus_size === 1 ? '' : 's'}`;
        originalityStatusText.textContent = data.status;

        // Apply status level styling (success / warning / danger)
        originalityStatusBadge.className = `originality-status-badge ${data.status_level}`;
        originalityProgressFill.className = `progress-bar-fill ${data.status_level}`;
        originalityProgressFill.style.width = `${Math.min(100, Math.max(0, data.similarity_score))}%`;
        originalityMessageBox.className = `originality-message-box ${data.status_level}`;
        originalityMessageText.textContent = data.message;

        originalityReportCard.classList.remove('hidden');
        originalityReportCard.scrollIntoView({ behavior: 'smooth' });

        const toastType = data.status_level === 'danger' ? 'error' : (data.status_level === 'warning' ? 'info' : 'success');
        showToast(`Originality assessment: ${data.status} (${data.similarity_score}% similarity)`, toastType);
      } else {
        showToast(data.message || 'Originality check failed.', 'error');
      }
    } catch (err) {
      showToast('Network error while checking originality. Please retry.', 'error');
    } finally {
      setBtnLoading(checkOriginalityBtn, false, 'Check Originality', '<i class="fa-solid fa-shield-halved"></i>');
    }
  }

  function escapeLatex(text) {
    if (!text) return '';
    return text
      .replace(/\\/g, '\\textbackslash{}')
      .replace(/[&%$#_{}~^]/g, '\\$&');
  }

  function escapeHtml(str) {
    if (!str) return '';
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  // ================= 7. EVENT LISTENERS ================= //

  function setupEventListeners() {
    // Auth Tab Switchers
    if (tabLogin) tabLogin.addEventListener('click', () => switchAuthTab('login'));
    if (tabSignup) tabSignup.addEventListener('click', () => switchAuthTab('signup'));
    if (authSwitchLink) {
      authSwitchLink.addEventListener('click', (e) => {
        e.preventDefault();
        switchAuthTab('signup');
      });
    }

    // Nav Switch
    if (navOpenLoginBtn && authSection && dashboardSection) {
      navOpenLoginBtn.addEventListener('click', () => {
        authSection.classList.remove('hidden');
        dashboardSection.classList.add('hidden');
        authSection.scrollIntoView({ behavior: 'smooth' });
      });
    }

    // Form Submissions
    if (loginForm) loginForm.addEventListener('submit', handleLogin);
    if (signupForm) signupForm.addEventListener('submit', handleSignup);
    if (logoutBtn) logoutBtn.addEventListener('click', handleLogout);
    if (paperForm) paperForm.addEventListener('submit', handleGeneratePaper);

    // Generation Mode Toggle Buttons
    if (modeAiBtn) {
      modeAiBtn.addEventListener('click', () => {
        setGenerationMode(true);
        showToast('AI Generation mode selected (via API)', 'info');
      });
    }
    if (modeRuleBtn) {
      modeRuleBtn.addEventListener('click', () => {
        setGenerationMode(false);
        showToast('Rule-Based Generation mode selected (Offline)', 'info');
      });
    }

    // Subject dropdown change
    if (subjectSelect) {
      subjectSelect.addEventListener('change', updateTopicSuggestions);
    }

    // Real-time password matching feedback
    if (signupConfirmPassword && signupPassword && pwMatchHint) {
      signupConfirmPassword.addEventListener('input', () => {
        const pw = signupPassword.value;
        const cpw = signupConfirmPassword.value;
        if (!cpw) {
          pwMatchHint.textContent = '';
        } else if (pw === cpw) {
          pwMatchHint.textContent = '✓ Passwords match';
          pwMatchHint.style.color = 'var(--success)';
        } else {
          pwMatchHint.textContent = '✕ Passwords do not match';
          pwMatchHint.style.color = 'var(--danger)';
        }
      });
    }

    // Password visibility toggles
    document.querySelectorAll('.toggle-pw-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const targetId = btn.dataset.target;
        const targetInput = document.getElementById(targetId);
        if (targetInput) {
          const isPassword = targetInput.type === 'password';
          targetInput.type = isPassword ? 'text' : 'password';
          btn.innerHTML = isPassword ? '<i class="fa-regular fa-eye-slash"></i>' : '<i class="fa-regular fa-eye"></i>';
        }
      });
    });

    // Toolbar Action buttons
    if (checkOriginalityBtn) checkOriginalityBtn.addEventListener('click', handleCheckOriginality);
    if (printPdfBtn) printPdfBtn.addEventListener('click', handlePrintPdf);
    if (copyFullTextBtn) copyFullTextBtn.addEventListener('click', handleCopyFullText);
    if (exportLatexBtn) exportLatexBtn.addEventListener('click', handleExportLatex);
  }

  // UI Helpers
  function setBtnLoading(btn, isLoading, text, iconHtml = '') {
    if (isLoading) {
      btn.disabled = true;
      btn.innerHTML = `<div class="academic-spinner" style="width:16px;height:16px;border-width:2px;"></div> <span>${text}</span>`;
    } else {
      btn.disabled = false;
      btn.innerHTML = `<span>${text}</span> ${iconHtml}`;
    }
  }

  function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    let icon = 'fa-info-circle';
    if (type === 'success') icon = 'fa-circle-check';
    if (type === 'error') icon = 'fa-circle-exclamation';

    toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${message}</span>`;
    toastContainer.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, 3500);
  }

  // Run initialization
  init();
});
