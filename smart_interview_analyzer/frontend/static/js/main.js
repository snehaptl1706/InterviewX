const themeToggle = document.getElementById('theme-toggle');
const pageShell = document.getElementById('page-shell');
const AudioContext = window.AudioContext || window.webkitAudioContext;

function applyTheme(theme) {
  if (theme === 'light') {
    document.body.classList.add('light-theme');
    themeToggle.textContent = 'Light';
  } else {
    document.body.classList.remove('light-theme');
    themeToggle.textContent = 'Dark';
  }
  localStorage.setItem('smartInterviewTheme', theme);
}

const savedTheme = localStorage.getItem('smartInterviewTheme') || 'dark';
applyTheme(savedTheme);

themeToggle?.addEventListener('click', () => {
  const nextTheme = document.body.classList.contains('light-theme') ? 'dark' : 'light';
  applyTheme(nextTheme);
});

function initPerformanceChart() {
  const performanceCanvas = document.getElementById('performanceChart');
  const scoreTrendCanvas = document.getElementById('scoreTrendChart');
  const confidenceTrendCanvas = document.getElementById('confidenceTrendChart');
  
  const labels = window.interviewDates || [];
  const scoreValues = window.interviewScores || [];
  const confidenceValues = window.confidenceScores || [];

  const chartConfig = {
    responsive: true,
    maintainAspectRatio: true,
    plugins: {
      legend: { display: true, position: 'top' },
      filler: { propagate: true },
    },
    scales: {
      x: { grid: { color: 'rgba(148, 163, 184, 0.1)' } },
      y: { beginAtZero: true, max: 100, grid: { color: 'rgba(148, 163, 184, 0.1)' } },
    },
  };

  // Performance Overview Chart (Combined)
  if (performanceCanvas) {
    new Chart(performanceCanvas, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Overall Score',
            data: scoreValues,
            borderColor: '#38bdf8',
            backgroundColor: 'rgba(56, 189, 248, 0.1)',
            fill: true,
            tension: 0.35,
            pointRadius: 4,
            pointBackgroundColor: '#38bdf8',
            pointBorderColor: '#fff',
            pointBorderWidth: 2,
          },
          {
            label: 'Confidence Score',
            data: confidenceValues,
            borderColor: '#a855f7',
            backgroundColor: 'rgba(168, 85, 247, 0.1)',
            fill: true,
            tension: 0.35,
            pointRadius: 4,
            pointBackgroundColor: '#a855f7',
            pointBorderColor: '#fff',
            pointBorderWidth: 2,
          },
        ],
      },
      options: chartConfig,
    });
  }

  // Score Trend Chart
  if (scoreTrendCanvas) {
    new Chart(scoreTrendCanvas, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Score Trend',
            data: scoreValues,
            borderColor: '#38bdf8',
            backgroundColor: 'rgba(56, 189, 248, 0.15)',
            fill: true,
            tension: 0.4,
            pointRadius: 5,
            pointBackgroundColor: '#38bdf8',
            pointBorderColor: '#0f172a',
            pointBorderWidth: 2,
            pointHoverRadius: 7,
          },
        ],
      },
      options: {
        ...chartConfig,
        plugins: {
          ...chartConfig.plugins,
          legend: { display: false },
        },
      },
    });
  }

  // Confidence Trend Chart
  if (confidenceTrendCanvas) {
    new Chart(confidenceTrendCanvas, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Confidence Trend',
            data: confidenceValues,
            borderColor: '#a855f7',
            backgroundColor: 'rgba(168, 85, 247, 0.15)',
            fill: true,
            tension: 0.4,
            pointRadius: 5,
            pointBackgroundColor: '#a855f7',
            pointBorderColor: '#0f172a',
            pointBorderWidth: 2,
            pointHoverRadius: 7,
          },
        ],
      },
      options: {
        ...chartConfig,
        plugins: {
          ...chartConfig.plugins,
          legend: { display: false },
        },
      },
    });
  }
}

initPerformanceChart();

const recordBtn = document.getElementById('recordBtn');
const stopBtn = document.getElementById('stopBtn');
const clearBtn = document.getElementById('clearBtn');
const recordStatus = document.getElementById('recordStatus');
const reviewAudio = document.getElementById('reviewAudio');
const analyzeBtn = document.getElementById('analyzeBtn');
const transcriptField = document.getElementById('transcript');
const analysisCard = document.getElementById('analysisCard');
const scoreValue = document.getElementById('scoreValue');
const confidenceValue = document.getElementById('confidenceValue');
const sentimentValue = document.getElementById('sentimentValue');
const emotionValue = document.getElementById('emotionValue');
const strengthsList = document.getElementById('strengthsList');
const weaknessesList = document.getElementById('weaknessesList');
const suggestionsList = document.getElementById('suggestionsList');
const startCameraBtn = document.getElementById('startCameraBtn');
const captureEmotionBtn = document.getElementById('captureEmotionBtn');
const emotionStatus = document.getElementById('emotionStatus');
const emotionVideo = document.getElementById('emotionVideo');
const roleSelect = document.getElementById('role');
const questionSelect = document.getElementById('question');
const questionInfo = document.getElementById('questionInfo');
const allInterviewQuestions = typeof window.INTERVIEW_QUESTIONS !== 'undefined' ? window.INTERVIEW_QUESTIONS : [];

function populateQuestions(role) {
  if (!questionSelect) return;
  const filtered = allInterviewQuestions.filter((item) => item.field === role);
  questionSelect.innerHTML = '';

  if (filtered.length === 0) {
    questionSelect.innerHTML = '<option value="">No questions available for this profession</option>';
    questionSelect.disabled = true;
    if (questionInfo) {
      questionInfo.textContent = 'No questions found for the selected profession.';
      questionInfo.style.color = '#ef4444';
    }
    return;
  }

  filtered.forEach((item) => {
    const option = document.createElement('option');
    option.value = item.question;
    option.textContent = item.question;
    option.dataset.field = item.field;
    if (item.difficulty) {
      option.textContent = `${item.question} (${item.difficulty})`;
    }
    questionSelect.appendChild(option);
  });
  questionSelect.disabled = false;
  if (questionInfo) {
    const label = role.replace(/_/g, ' ').replace(/\b\w/g, (m) => m.toUpperCase());
    questionInfo.textContent = `Showing ${filtered.length} questions for ${label}.`;
    questionInfo.style.color = '#64748b';
  }
}

if (roleSelect) {
  roleSelect.addEventListener('change', () => {
    populateQuestions(roleSelect.value);
  });
}

function initInterviewQuestions() {
  if (!roleSelect || !questionSelect) return;
  const initialRole = roleSelect.value || roleSelect.options[0]?.value;
  if (initialRole) {
    roleSelect.value = initialRole;
    populateQuestions(initialRole);
  }
}

initInterviewQuestions();

let mediaRecorder;
let webcamStream = null;
let detectedEmotion = null;
let detectedEmotionConfidence = 0;
let audioChunks = [];
let recordedBlob;
let recordingStart;
let recordingDuration = 0;
let pauseCount = 0;

function resetRecorder() {
  recordedBlob = null;
  audioChunks = [];
  recordingDuration = 0;
  pauseCount = 0;
  reviewAudio.hidden = true;
  reviewAudio.src = '';
  detectedEmotion = null;
  detectedEmotionConfidence = 0;
  if (emotionValue) {
    emotionValue.textContent = 'Unknown';
  }
}

function stopCamera() {
  if (webcamStream) {
    webcamStream.getTracks().forEach((track) => track.stop());
    webcamStream = null;
  }
  if (emotionVideo) {
    emotionVideo.hidden = true;
    emotionVideo.srcObject = null;
  }
  if (captureEmotionBtn) {
    captureEmotionBtn.disabled = true;
    captureEmotionBtn.classList.add('disabled');
  }
}

startCameraBtn?.addEventListener('click', async () => {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    emotionStatus.textContent = '❌ Webcam not supported in this browser.';
    emotionStatus.style.color = '#ef4444';
    return;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    webcamStream = stream;
    if (emotionVideo) {
      emotionVideo.srcObject = stream;
      emotionVideo.hidden = false;
    }
    emotionStatus.textContent = '🎥 Webcam is live. Capture a frame to detect emotion.';
    emotionStatus.style.color = '#38bdf8';
    captureEmotionBtn.disabled = false;
    captureEmotionBtn.classList.remove('disabled');
  } catch (error) {
    emotionStatus.textContent = '❌ Unable to access webcam. Please allow camera access.';
    emotionStatus.style.color = '#ef4444';
  }
});

captureEmotionBtn?.addEventListener('click', async () => {
  if (!webcamStream || !emotionVideo) {
    emotionStatus.textContent = '❌ Start the webcam first.';
    return;
  }

  emotionStatus.textContent = '🧠 Detecting emotion from the webcam...';
  emotionStatus.style.color = '#38bdf8';

  const canvas = document.createElement('canvas');
  canvas.width = emotionVideo.videoWidth || 640;
  canvas.height = emotionVideo.videoHeight || 480;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(emotionVideo, 0, 0, canvas.width, canvas.height);
  const imageData = canvas.toDataURL('image/png');

  try {
    const response = await fetch('/detect_emotion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image: imageData }),
    });
    const data = await response.json();

    if (!response.ok) {
      emotionStatus.textContent = `❌ ${data.error || 'Failed to detect emotion.'}`;
      emotionStatus.style.color = '#ef4444';
      return;
    }

    detectedEmotion = data.emotion;
    detectedEmotionConfidence = data.confidence || 0;
    if (emotionValue) {
      emotionValue.textContent = `${detectedEmotion} ${detectedEmotionConfidence ? '(' + detectedEmotionConfidence + '%)' : ''}`;
    }
    emotionStatus.textContent = `✅ Detected emotion: ${detectedEmotion}`;
    emotionStatus.style.color = '#22c55e';
  } catch (error) {
    emotionStatus.textContent = '❌ Emotion detection failed. Try again.';
    emotionStatus.style.color = '#ef4444';
  }
});

async function decodeAudioData(audioContext, arrayBuffer) {
  if (typeof audioContext.decodeAudioData === 'function') {
    try {
      return await audioContext.decodeAudioData(arrayBuffer);
    } catch (error) {
      return new Promise((resolve, reject) => {
        audioContext.decodeAudioData(arrayBuffer, resolve, reject);
      });
    }
  }
  return null;
}

async function countPauses(blob) {
  if (!AudioContext) return 0;
  const audioContext = new AudioContext();
  const arrayBuffer = await blob.arrayBuffer();
  const audioBuffer = await decodeAudioData(audioContext, arrayBuffer);
  if (!audioBuffer) return 0;

  const channelData = audioBuffer.getChannelData(0);
  const threshold = 0.02;
  const minSilenceSamples = audioBuffer.sampleRate * 0.25;
  let silentFrames = 0;
  let pauses = 0;

  for (let i = 0; i < channelData.length; i++) {
    const amplitude = Math.abs(channelData[i]);
    if (amplitude < threshold) {
      silentFrames += 1;
    } else {
      if (silentFrames > minSilenceSamples) {
        pauses += 1;
      }
      silentFrames = 0;
    }
  }

  return pauses;
}

function encodeWAV(audioBuffer) {
  const numChannels = audioBuffer.numberOfChannels;
  const sampleRate = audioBuffer.sampleRate;
  const samples = audioBuffer.length * numChannels;
  const buffer = new ArrayBuffer(44 + samples * 2);
  const view = new DataView(buffer);

  function writeString(view, offset, string) {
    for (let i = 0; i < string.length; i++) {
      view.setUint8(offset + i, string.charCodeAt(i));
    }
  }

  let offset = 0;
  writeString(view, offset, 'RIFF');
  offset += 4;
  view.setUint32(offset, 36 + samples * 2, true);
  offset += 4;
  writeString(view, offset, 'WAVE');
  offset += 4;
  writeString(view, offset, 'fmt ');
  offset += 4;
  view.setUint32(offset, 16, true);
  offset += 4;
  view.setUint16(offset, 1, true);
  offset += 2;
  view.setUint16(offset, numChannels, true);
  offset += 2;
  view.setUint32(offset, sampleRate, true);
  offset += 4;
  view.setUint32(offset, sampleRate * numChannels * 2, true);
  offset += 4;
  view.setUint16(offset, numChannels * 2, true);
  offset += 2;
  view.setUint16(offset, 16, true);
  offset += 2;
  writeString(view, offset, 'data');
  offset += 4;
  view.setUint32(offset, samples * 2, true);
  offset += 4;

  const channels = [];
  for (let i = 0; i < numChannels; i++) {
    channels.push(audioBuffer.getChannelData(i));
  }

  let sampleIndex = 0;
  while (sampleIndex < audioBuffer.length) {
    for (let channel = 0; channel < numChannels; channel++) {
      const sample = Math.max(-1, Math.min(1, channels[channel][sampleIndex]));
      view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
      offset += 2;
    }
    sampleIndex++;
  }

  return view;
}

async function convertToWav(blob) {
  if (!AudioContext) return blob;
  const audioContext = new AudioContext();
  const arrayBuffer = await blob.arrayBuffer();
  const audioBuffer = await decodeAudioData(audioContext, arrayBuffer);
  if (!audioBuffer) {
    return blob;
  }
  const wavBuffer = encodeWAV(audioBuffer);
  return new Blob([wavBuffer], { type: 'audio/wav' });
}

recordBtn?.addEventListener('click', async () => {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    recordStatus.textContent = '❌ Microphone recording is not supported in this browser.';
    recordStatus.style.color = '#ef4444';
    return;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
    audioChunks = [];
    recordingStart = Date.now();
    recordStatus.textContent = '🎙️ Recording your answer...';
    recordStatus.style.color = '#38bdf8';
    recordBtn.disabled = true;
    recordBtn.classList.add('recording');
    stopBtn.disabled = false;
    stopBtn.classList.remove('disabled');

    mediaRecorder.ondataavailable = (event) => {
      audioChunks.push(event.data);
    };

    mediaRecorder.onstop = async () => {
      recordedBlob = new Blob(audioChunks, { type: 'audio/webm' });
      recordingDuration = (Date.now() - recordingStart) / 1000;
      pauseCount = await countPauses(recordedBlob);
      reviewAudio.src = URL.createObjectURL(recordedBlob);
      reviewAudio.hidden = false;
      stream.getTracks().forEach((track) => track.stop());
      recordStatus.textContent = `✅ Recording saved. Duration: ${recordingDuration.toFixed(1)}s, Pauses: ${pauseCount}. You can review and re-record if needed.`;
      recordStatus.style.color = '#10b981';
    };

    mediaRecorder.onerror = (event) => {
      recordStatus.textContent = `❌ Recording error: ${event.error}`;
      recordStatus.style.color = '#ef4444';
    };

    mediaRecorder.start();
  } catch (err) {
    recordStatus.textContent = '❌ Microphone access denied. Enable microphone permission and try again.';
    recordStatus.style.color = '#ef4444';
  }
});

stopBtn?.addEventListener('click', () => {
  if (mediaRecorder && mediaRecorder.state === 'recording') {
    mediaRecorder.stop();
  }
  recordBtn.disabled = false;
  recordBtn.classList.remove('recording');
  recordStatus.textContent = '⏸️ Processing recording...';
  recordStatus.style.color = '#f59e0b';
  stopBtn.disabled = true;
  stopBtn.classList.add('disabled');
});

clearBtn?.addEventListener('click', () => {
  resetRecorder();
  recordStatus.textContent = '✨ Recording cleared. Ready for a new take.';
  recordStatus.style.color = '#10b981';
  transcriptField.value = '';
  analysisCard.hidden = true;
  recordBtn.disabled = false;
  recordBtn.classList.remove('recording');
  stopBtn.disabled = true;
  stopBtn.classList.add('disabled');
});

analyzeBtn?.addEventListener('click', async () => {
  const question = document.getElementById('question')?.value || '';
  const jobRole = document.getElementById('role')?.value || '';
  const transcript = transcriptField?.value || '';

  if (!recordedBlob && !transcript.trim()) {
    recordStatus.textContent = '❌ Please record an answer or enter a transcript.';
    recordStatus.style.color = '#ef4444';
    return;
  }

  const formData = new FormData();
  formData.append('question', question);
  formData.append('job_role', jobRole);
  formData.append('duration', recordingDuration.toString());
  formData.append('pauses', pauseCount.toString());
  if (detectedEmotion) {
    formData.append('emotion_label', detectedEmotion);
    formData.append('emotion_confidence', detectedEmotionConfidence.toString());
  }
  if (recordedBlob) {
    const uploadBlob = recordedBlob.type === 'audio/wav' ? recordedBlob : await convertToWav(recordedBlob);
    formData.append('audio_data', uploadBlob, 'answer.wav');
  }
  formData.append('transcript', transcript);

  analyzeBtn.disabled = true;
  analyzeBtn.textContent = '⏳ Processing...';
  recordStatus.textContent = '🎙️ Transcribing audio...';
  recordStatus.style.color = '#38bdf8';

  try {
    const response = await fetch('/analyze', {
      method: 'POST',
      body: formData,
    });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || 'Unable to analyze answer.');
    }

    if (data.transcript) {
      transcriptField.value = data.transcript;
      recordStatus.textContent = '✅ Transcript auto-filled from recording.';
      recordStatus.style.color = '#10b981';
    }
    
    recordStatus.textContent = `✅ Analysis complete! Duration: ${recordingDuration.toFixed(1)}s, Pauses detected: ${pauseCount}`;
    recordStatus.style.color = '#10b981';
    displayAnalysis(data.analysis);
  } catch (error) {
    recordStatus.textContent = `❌ Error: ${error.message}`;
    recordStatus.style.color = '#ef4444';
  }

  analyzeBtn.disabled = false;
  analyzeBtn.textContent = '🎯 Analyze answer';
});

function displayAnalysis(analysis) {
  if (!analysisCard) return;
  scoreValue.textContent = analysis.score;
  confidenceValue.textContent = `${analysis.confidence_score}%`;
  sentimentValue.textContent = analysis.sentiment;
  if (emotionValue) {
    emotionValue.textContent = analysis.emotion ? `${analysis.emotion} ${analysis.emotion_confidence ? '(' + analysis.emotion_confidence + '%)' : ''}` : 'Unknown';
  }

  strengthsList.innerHTML = analysis.strengths.map((item) => `<li>${item}</li>`).join('');
  weaknessesList.innerHTML = analysis.weaknesses.map((item) => `<li>${item}</li>`).join('');
  suggestionsList.innerHTML = analysis.suggestions.map((item) => `<li>${item}</li>`).join('');
  analysisCard.hidden = false;
}

const chatLaunchButton = document.getElementById('chatLaunchButton');
const chatCloseButton = document.getElementById('chatCloseButton');
const chatWidgetPanel = document.getElementById('chatWidgetPanel');
const chatWidgetMessages = document.getElementById('chatWidgetMessages');
const chatWidgetForm = document.getElementById('chatWidgetForm');
const chatWidgetInput = document.getElementById('chatWidgetInput');
const chatWidgetSuggested = document.getElementById('chatWidgetSuggested');
let chatMessageCount = 0;

function openChatWidget() {
  if (!chatWidgetPanel) return;
  chatWidgetPanel.classList.remove('closing');
  chatWidgetPanel.classList.add('open');
  chatWidgetPanel.setAttribute('aria-hidden', 'false');
  if (chatWidgetInput) {
    chatWidgetInput.focus();
  }
  if (chatWidgetMessages && chatWidgetMessages.children.length === 0) {
    addChatMessage("👋 Hi there! I'm your AI interview coach. Ask me anything to build confidence for your next interview.", 'bot');
  }
}

function closeChatWidget() {
  if (!chatWidgetPanel) return;
  chatWidgetPanel.classList.add('closing');
  chatWidgetPanel.setAttribute('aria-hidden', 'true');
  setTimeout(() => {
    chatWidgetPanel.classList.remove('open', 'closing');
  }, 300);
}

function addChatMessage(content, sender) {
  if (!chatWidgetMessages) return;
  const messageGroup = document.createElement('div');
  messageGroup.className = `message-group ${sender}`;

  const messageDiv = document.createElement('div');
  messageDiv.className = `message ${sender}`;

  const messageContent = document.createElement('div');
  messageContent.className = 'message-content';

  if (sender === 'bot') {
    content = content.replace(/\n/g, '<br>');
    content = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    content = content.replace(/\*(.*?)\*/g, '<em>$1</em>');
  }

  messageContent.innerHTML = `<p>${content}</p>`;
  messageDiv.appendChild(messageContent);
  messageGroup.appendChild(messageDiv);
  chatWidgetMessages.appendChild(messageGroup);
  chatWidgetMessages.scrollTop = chatWidgetMessages.scrollHeight;
  setTimeout(() => {
    chatWidgetMessages.scrollTop = chatWidgetMessages.scrollHeight;
  }, 50);

  chatMessageCount += 1;
  if (chatMessageCount > 2 && chatWidgetSuggested) {
    chatWidgetSuggested.style.display = 'none';
  }
}

function showChatLoading() {
  if (!chatWidgetMessages) return null;
  const loadingId = `loading-${Date.now()}`;
  const messageGroup = document.createElement('div');
  messageGroup.className = 'message-group loading';
  messageGroup.id = loadingId;

  const messageDiv = document.createElement('div');
  messageDiv.className = 'message bot';

  const messageContent = document.createElement('div');
  messageContent.className = 'message-content';
  messageContent.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';

  messageDiv.appendChild(messageContent);
  messageGroup.appendChild(messageDiv);
  chatWidgetMessages.appendChild(messageGroup);
  chatWidgetMessages.scrollTop = chatWidgetMessages.scrollHeight;
  setTimeout(() => {
    chatWidgetMessages.scrollTop = chatWidgetMessages.scrollHeight;
  }, 50);

  return loadingId;
}

function removeChatLoading(loadingId) {
  const loadingElement = document.getElementById(loadingId);
  if (loadingElement) {
    loadingElement.remove();
  }
}

async function handleChatSubmit(event) {
  event.preventDefault();
  if (!chatWidgetInput) return;

  const message = chatWidgetInput.value.trim();
  if (!message) return;

  addChatMessage(message, 'user');
  chatWidgetInput.value = '';
  chatWidgetInput.focus();

  const loadingId = showChatLoading();

  try {
    const response = await fetch('/api/general_chatbot', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ userQuestion: message }),
    });
    const data = await response.json();
    removeChatLoading(loadingId);

    if (data.success) {
      addChatMessage(data.response, 'bot');
    } else {
      addChatMessage(data.response || data.error || 'Sorry, I could not answer that right now.', 'bot');
    }
  } catch (error) {
    removeChatLoading(loadingId);
    addChatMessage('Sorry, I encountered an error. Please try again.', 'bot');
    console.error('Chat widget error:', error);
  }
}

function sendChatbotMessage(message) {
  if (!chatWidgetInput) return;
  chatWidgetInput.value = message;
  chatWidgetForm?.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
}

function initChatWidget() {
  if (!chatLaunchButton || !chatCloseButton || !chatWidgetForm) return;
  chatLaunchButton.addEventListener('click', openChatWidget);
  chatCloseButton.addEventListener('click', closeChatWidget);

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && chatWidgetPanel?.classList.contains('open')) {
      closeChatWidget();
    }
  });

  chatWidgetForm.addEventListener('submit', handleChatSubmit);
  chatWidgetInput?.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleChatSubmit(event);
    }
  });
}

initChatWidget();
