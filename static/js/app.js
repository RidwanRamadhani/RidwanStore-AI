/**
 * RidwanStore AI Chatbot Client Logic
 * Menangani interaksi percakapan, panggilan API, panel transparansi AI,
 * simulator cicilan, dan evaluator 27 skenario pengujian sistem.
 */

// Helper deteksi apakah teks berhubungan dengan WhatsApp (Mencegah false positive seperti kata "wanita", "warna", "waktu")
function isWhatsAppQuery(text) {
    if (!text) return false;
    const lower = text.toLowerCase().trim();
    // Cocokkan HANYA kata spesifik WhatsApp atau singkatan 'wa' yang diikuti/didahului kata kontak, bukan bagian dari kata lain
    return /\b(whatsapp|wa\s*cs|chat\s*wa|admin\s*wa|nomor\s*wa|no\s*wa|hubungi\s*wa|cs\s*wa)\b/i.test(lower);
}

// State Aplikasi
const AppState = {
    messages: [], // Riwayat pesan { id, sender, text, time, meta }
    selectedMessageMeta: null,
    evaluationData: null,
    currentFilter: 'all'
};

// Elemen DOM
const dom = {
    chatMessages: document.getElementById('chat-messages'),
    chatForm: document.getElementById('chat-form'),
    chatInput: document.getElementById('chat-input'),
    btnSend: document.getElementById('btn-send'),
    btnClearInput: document.getElementById('btn-clear-input'),
    charCount: document.getElementById('char-count'),
    validationAlert: document.getElementById('validation-alert'),
    typingIndicator: document.getElementById('typing-indicator'),
    btnResetChat: document.getElementById('btn-reset-chat'),
    btnToggleInspector: document.getElementById('btn-toggle-inspector'),
    btnCloseInspector: document.getElementById('btn-close-inspector'),
    inspectorPanel: document.getElementById('inspector-panel'),
    
    // Elemen Inspector
    inspStatusBadge: document.getElementById('insp-status-badge'),
    inspConfidence: document.getElementById('insp-confidence'),
    inspTime: document.getElementById('insp-time'),
    inspDetectedIntent: document.getElementById('insp-detected-intent'),
    inspRawText: document.getElementById('insp-raw-text'),
    inspCleanedText: document.getElementById('insp-cleaned-text'),
    inspNormalizedText: document.getElementById('insp-normalized-text'),
    inspReplacements: document.getElementById('insp-replacements-container'),
    inspTokens: document.getElementById('insp-tokens'),
    inspRankingContainer: document.getElementById('insp-ranking-container'),
    inspReasonText: document.getElementById('insp-reason-text'),

    // Modals
    modalEvaluator: document.getElementById('modal-evaluator'),
    btnOpenEvaluator: document.getElementById('btn-open-evaluator'),
    btnRunEvaluation: document.getElementById('btn-run-evaluation'),
    evalTableBody: document.getElementById('eval-table-body'),
    evalTotal: document.getElementById('eval-total'),
    evalPassed: document.getElementById('eval-passed'),
    evalAccuracy: document.getElementById('eval-accuracy'),
    evalTime: document.getElementById('eval-time'),

    modalSimulator: document.getElementById('modal-simulator'),
    btnOpenSimulator: document.getElementById('btn-open-simulator'),
    simPrice: document.getElementById('sim-price'),
    simTenor: document.getElementById('sim-tenor'),
    simDp: document.getElementById('sim-dp'),
    resMonthly: document.getElementById('res-monthly'),
    resDp: document.getElementById('res-dp'),
    resRate: document.getElementById('res-rate'),
    resTotalInterest: document.getElementById('res-total-interest'),
    resTotalPayable: document.getElementById('res-total-payable'),

    modalKb: document.getElementById('modal-kb'),
    btnOpenKb: document.getElementById('btn-open-kb'),
    kbIntentsGrid: document.getElementById('kb-intents-grid')
};

// Inisialisasi Aplikasi
document.addEventListener('DOMContentLoaded', () => {
    initEvents();
    updateSimulation();
    fetchIntentsList();
});

// Event Listeners
function initEvents() {
    // Submit Chat
    dom.chatForm.addEventListener('submit', handleFormSubmit);

    // Textarea auto-resize & key listener
    dom.chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            dom.chatForm.dispatchEvent(new Event('submit'));
        }
    });

    dom.chatInput.addEventListener('input', () => {
        const len = dom.chatInput.value.length;
        dom.charCount.textContent = `${len} karakter`;
        if (len > 0) {
            dom.btnClearInput.classList.remove('hidden');
        } else {
            dom.btnClearInput.classList.add('hidden');
        }
        // Auto grow
        dom.chatInput.style.height = 'auto';
        dom.chatInput.style.height = Math.min(dom.chatInput.scrollHeight, 120) + 'px';
    });

    dom.btnClearInput.addEventListener('click', () => {
        dom.chatInput.value = '';
        dom.chatInput.style.height = 'auto';
        dom.charCount.textContent = '0 karakter';
        dom.btnClearInput.classList.add('hidden');
        dom.chatInput.focus();
    });

    // Reset Chat
    dom.btnResetChat.addEventListener('click', resetChat);

    // Inspector Toggle
    dom.btnToggleInspector.addEventListener('click', () => {
        dom.inspectorPanel.classList.toggle('open');
    });
    dom.btnCloseInspector.addEventListener('click', () => {
        dom.inspectorPanel.classList.remove('open');
    });

    // Delegasi Klik Quick Chips
    document.addEventListener('click', (e) => {
        const chip = e.target.closest('.quick-chip');
        if (chip) {
            const query = chip.dataset.query || chip.textContent.trim();
            
            // Pengalihan Langsung ke WhatsApp CS HANYA jika benar-benar berkaitan dengan WA
            if (chip.dataset.isWa === 'true' || isWhatsAppQuery(query)) {
                window.open('https://wa.me/6289668251739?text=Halo%20Admin%20RidwanStore%20AI,%20saya%20butuh%20bantuan%20layanan%20toko', '_blank');
                return;
            }

            sendUserMessage(query);
        }
    });

    // Modal Evaluator
    dom.btnOpenEvaluator.addEventListener('click', () => {
        dom.modalEvaluator.classList.remove('hidden');
        if (!AppState.evaluationData) {
            runEvaluationSuite();
        }
    });
    dom.btnRunEvaluation.addEventListener('click', runEvaluationSuite);

    // Modal Simulator
    dom.btnOpenSimulator.addEventListener('click', () => {
        dom.modalSimulator.classList.remove('hidden');
        updateSimulation();
    });
    dom.simPrice.addEventListener('input', updateSimulation);
    dom.simTenor.addEventListener('change', updateSimulation);
    dom.simDp.addEventListener('change', updateSimulation);

    // Modal Basis Pengetahuan
    dom.btnOpenKb.addEventListener('click', () => {
        dom.modalKb.classList.remove('hidden');
    });

    // Close Modals
    document.querySelectorAll('.btn-close-modal').forEach(btn => {
        btn.addEventListener('click', () => {
            const modalId = btn.dataset.modal;
            document.getElementById(modalId).classList.add('hidden');
        });
    });

    // Filter Tabs di Evaluator
    document.querySelectorAll('.filter-tab').forEach(tab => {
        tab.addEventListener('click', (e) => {
            document.querySelectorAll('.filter-tab').forEach(t => t.classList.remove('active', 'bg-slate-900', 'text-white'));
            tab.classList.add('active', 'bg-slate-900', 'text-white');
            AppState.currentFilter = tab.dataset.filter;
            renderEvaluationTable();
        });
    });
}

// Format Markdown Sederhana untuk Tampilan Bot
function formatMarkdown(text) {
    if (!text) return '';
    let html = text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');

    // Markdown Links [text](url)
    html = html.replace(/\[(.*?)\]\((https?:\/\/[^\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="text-emerald-700 hover:text-emerald-800 font-bold underline inline-flex items-center gap-1">$1 <i data-lucide="external-link" class="w-3 h-3 inline"></i></a>');

    // Bold **text**
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

    // Code `code`
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

    // Baris baru menjadi paragraf atau break
    const lines = html.split('\n');
    let inList = false;
    let result = '';

    for (let line of lines) {
        line = line.trim();
        if (line.startsWith('• ') || line.startsWith('- ')) {
            if (!inList) {
                result += '<ul class="list-disc list-inside space-y-1 my-1 text-slate-700">';
                inList = true;
            }
            result += `<li>${line.substring(2)}</li>`;
        } else if (/^\d+\.\s/.test(line)) {
            if (!inList) {
                result += '<ol class="list-decimal list-inside space-y-1 my-1 text-slate-700">';
                inList = true;
            }
            result += `<li>${line.replace(/^\d+\.\s/, '')}</li>`;
        } else {
            if (inList) {
                result += '</ul>';
                inList = false;
            }
            if (line.length > 0) {
                result += `<p class="mb-1">${line}</p>`;
            }
        }
    }
    if (inList) {
        result += '</ul>';
    }

    return result;
}

// Kirim Pesan Pengguna
async function handleFormSubmit(e) {
    e.preventDefault();
    const message = dom.chatInput.value.trim();

    // Validasi Teks Kosong (Ketentuan PRD Wajib)
    if (!message) {
        dom.validationAlert.classList.remove('hidden');
        dom.chatInput.focus();
        return;
    }
    dom.validationAlert.classList.add('hidden');

    dom.chatInput.value = '';
    dom.chatInput.style.height = 'auto';
    dom.charCount.textContent = '0 karakter';
    dom.btnClearInput.classList.add('hidden');

    await sendUserMessage(message);
}

// Fungsi Mengirim Pesan ke Backend Flask
async function sendUserMessage(text) {
    if (!text || !text.trim()) {
        dom.validationAlert.classList.remove('hidden');
        return;
    }

    // Tambahkan Bubble Pesan Pengguna
    appendUserBubble(text);
    
    // Tampilkan Indikator Mengetik
    dom.typingIndicator.classList.remove('hidden');
    dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });
        const data = await response.json();

        dom.typingIndicator.classList.add('hidden');

        if (data.status === 'success') {
            const aiData = data.data;
            appendBotBubble(aiData);
            updateInspectorPanel(aiData);
            
            // Auto open inspector on larger screens for demonstration
            if (window.innerWidth >= 1024) {
                dom.inspectorPanel.classList.add('open');
            }
        } else {
            appendSystemErrorBubble("Terjadi kesalahan pada server saat memproses pesan.");
        }
    } catch (err) {
        dom.typingIndicator.classList.add('hidden');
        appendSystemErrorBubble("Gagal menghubungi server AI: " + err.message);
    }
}

// Render Bubble Pesan Pengguna
function appendUserBubble(text) {
    const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const bubble = document.createElement('div');
    bubble.className = 'flex items-start justify-end space-x-3 message-fade-in';
    bubble.innerHTML = `
        <div class="max-w-xl bg-slate-900 text-white rounded-2xl rounded-tr-sm p-3.5 shadow-sm space-y-1">
            <div class="flex items-center justify-between space-x-4 pb-1 border-b border-slate-800 text-[10px] text-slate-400">
                <span class="font-semibold text-slate-300">Anda</span>
                <span>${timeStr}</span>
            </div>
            <div class="text-sm font-normal text-slate-100 whitespace-pre-wrap break-words leading-relaxed">
                ${escapeHtml(text)}
            </div>
        </div>
        <div class="w-8 h-8 rounded-full bg-slate-200 text-slate-700 flex items-center justify-center shrink-0 shadow-sm mt-0.5">
            <i data-lucide="user" class="w-4 h-4"></i>
        </div>
    `;
    dom.chatMessages.appendChild(bubble);
    dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;
    lucide.createIcons();
}

// Render Bubble Pesan Bot Lengkap dengan Info Transparansi AI
function appendBotBubble(aiData) {
    const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const msgId = 'msg-' + Date.now();
    
    // Status Badge Styling
    let badgeClass = 'bg-emerald-100 text-emerald-800 border-emerald-200';
    let statusLabel = '✓ Normal';
    if (aiData.status === 'ambigu') {
        badgeClass = 'bg-amber-100 text-amber-800 border-amber-300';
        statusLabel = '⚠️ Ambigu';
    } else if (aiData.status === 'fallback') {
        badgeClass = 'bg-rose-100 text-rose-800 border-rose-200';
        statusLabel = '✕ Fallback';
    }

    const bubble = document.createElement('div');
    bubble.className = 'flex items-start space-x-3 message-fade-in';
    bubble.id = msgId;

    // Render chips jika ada
    let chipsHtml = '';
    if (aiData.suggested_chips && aiData.suggested_chips.length > 0) {
        chipsHtml = `
            <div class="pt-2 flex flex-wrap gap-1.5 border-t border-slate-100 mt-2">
                ${aiData.suggested_chips.map(chip => {
                    const isWaChip = isWhatsAppQuery(chip);
                    const chipClass = isWaChip 
                        ? 'quick-chip bg-emerald-600 text-white hover:bg-emerald-700 border border-emerald-600 font-semibold shadow-sm'
                        : 'quick-chip bg-slate-50 text-slate-700 hover:bg-emerald-50 hover:text-emerald-800 border border-slate-200';
                    const icon = isWaChip ? '<i data-lucide="message-circle" class="w-3 h-3 mr-1 inline"></i>' : '';
                    return `
                        <button class="${chipClass}"
                                data-is-wa="${isWaChip ? 'true' : 'false'}"
                                data-query="${escapeHtml(chip)}">
                            ${icon}${escapeHtml(chip)}
                        </button>
                    `;
                }).join('')}
            </div>
        `;
    }

    // Tombol Aksi Langsung WhatsApp CS jika intent komplain_cs atau relevan
    let waTriggerHtml = '';
    const isWaIntent = aiData.detected_intent === 'komplain_cs' || 
                       (aiData.suggested_chips && aiData.suggested_chips.some(c => isWhatsAppQuery(c)));
    if (isWaIntent) {
        waTriggerHtml = `
            <div class="mt-2.5 p-3 bg-gradient-to-r from-emerald-600 to-teal-700 rounded-xl text-white shadow-md flex flex-wrap items-center justify-between gap-2.5 text-xs">
                <div class="flex items-center space-x-2.5">
                    <div class="w-9 h-9 rounded-xl bg-white/20 backdrop-blur-sm flex items-center justify-center shrink-0 text-white">
                        <i data-lucide="message-circle" class="w-5 h-5"></i>
                    </div>
                    <div>
                        <div class="font-bold text-white text-xs">Customer Service WhatsApp</div>
                        <div class="text-[11px] text-emerald-100 font-mono">0896-6825-1739 • rramadhani738@gmail.com</div>
                    </div>
                </div>
                <a href="https://wa.me/6289668251739?text=Halo%20Admin%20RidwanStore%20AI,%20saya%20butuh%20bantuan%20layanan%20toko"
                   target="_blank"
                   rel="noopener noreferrer"
                   class="inline-flex items-center space-x-1.5 px-3.5 py-2 rounded-xl bg-white text-emerald-800 hover:bg-emerald-50 font-bold text-xs transition shadow-sm active:scale-95">
                    <i data-lucide="send" class="w-3.5 h-3.5 text-emerald-600"></i>
                    <span>Chat WhatsApp Sekarang</span>
                </a>
            </div>
        `;
    }

    // Mini installment trigger jika intent skema_cicilan
    let simulationTriggerHtml = '';
    if (aiData.detected_intent === 'skema_cicilan') {
        simulationTriggerHtml = `
            <div class="mt-2.5 p-2.5 bg-emerald-50 rounded-xl border border-emerald-200 flex items-center justify-between text-xs">
                <span class="text-emerald-900 font-medium flex items-center">
                    <i data-lucide="calculator" class="w-4 h-4 mr-1 text-emerald-700"></i>
                    Mau hitung angsuran pasti pakaian pilihan Anda?
                </span>
                <button onclick="document.getElementById('modal-simulator').classList.remove('hidden'); updateSimulation();"
                        class="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-[11px] transition shadow-sm">
                    Buka Kalkulator Cicilan
                </button>
            </div>
        `;
    }

    bubble.innerHTML = `
        <div class="w-8 h-8 rounded-full bg-gradient-to-tr from-brand-600 to-emerald-400 flex items-center justify-center text-white shrink-0 shadow-sm mt-0.5">
            <i data-lucide="bot" class="w-4 h-4"></i>
        </div>
        <div class="max-w-2xl bg-white rounded-2xl rounded-tl-sm p-4 shadow-sm border border-slate-200/90 space-y-2">
            <!-- Header Bubble: Nama & Transparansi Badge -->
            <div class="flex flex-wrap items-center justify-between gap-1 pb-1.5 border-b border-slate-100">
                <div class="flex items-center space-x-1.5">
                    <span class="font-bold text-xs text-slate-900">RidwanStore Assistant</span>
                    <span class="px-2 py-0.5 rounded-full text-[10px] font-bold border ${badgeClass}">
                        ${statusLabel}: ${escapeHtml(aiData.intent_name)} (${aiData.confidence_percent})
                    </span>
                </div>
                <div class="flex items-center space-x-2 text-[10px] text-slate-400 font-mono">
                    <span>${aiData.elapsed_ms}ms</span>
                    <span>•</span>
                    <span>${timeStr}</span>
                </div>
            </div>

            <!-- Konten Balasan -->
            <div class="bot-formatted-content text-sm text-slate-800 leading-relaxed">
                ${formatMarkdown(aiData.response)}
            </div>

            ${waTriggerHtml}
            ${simulationTriggerHtml}

            <!-- Tombol Inspeksi Penalaran AI -->
            <div class="pt-2 flex items-center justify-between text-xs text-slate-500 border-t border-slate-100">
                <button type="button" class="btn-inspect-meta inline-flex items-center text-[11px] font-semibold text-indigo-600 hover:text-indigo-800 transition">
                    <i data-lucide="cpu" class="w-3.5 h-3.5 mr-1"></i>
                    Lihat Alur Penalaran AI
                </button>
                <span class="text-[10px] text-slate-400">Model: Hybrid TF-IDF & Keyword</span>
            </div>

            <!-- Chips Rekomendasi Selanjutnya -->
            ${chipsHtml}
        </div>
    `;

    // Pasang listener pada tombol inspeksi bubble
    const btnInspect = bubble.querySelector('.btn-inspect-meta');
    btnInspect.addEventListener('click', () => {
        updateInspectorPanel(aiData);
        dom.inspectorPanel.classList.add('open');
    });

    dom.chatMessages.appendChild(bubble);
    dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;
    lucide.createIcons();
}

function appendSystemErrorBubble(msg) {
    const bubble = document.createElement('div');
    bubble.className = 'flex items-center justify-center message-fade-in my-2';
    bubble.innerHTML = `
        <div class="bg-rose-50 border border-rose-200 text-rose-700 px-3 py-1.5 rounded-xl text-xs flex items-center space-x-1.5">
            <i data-lucide="alert-triangle" class="w-4 h-4 text-rose-600"></i>
            <span>${escapeHtml(msg)}</span>
        </div>
    `;
    dom.chatMessages.appendChild(bubble);
    dom.chatMessages.scrollTop = dom.chatMessages.scrollHeight;
    lucide.createIcons();
}

// Update Panel Transparansi AI
function updateInspectorPanel(aiData) {
    if (!aiData) return;

    // Status Badge
    let badgeClass = 'bg-emerald-100 text-emerald-800 border-emerald-200';
    let statusText = 'NORMAL';
    if (aiData.status === 'ambigu') {
        badgeClass = 'bg-amber-100 text-amber-800 border-amber-300';
        statusText = 'AMBIGU (MULTI-TOPIK)';
    } else if (aiData.status === 'fallback') {
        badgeClass = 'bg-rose-100 text-rose-800 border-rose-200';
        statusText = 'FALLBACK / OUT-OF-SCOPE';
    }

    dom.inspStatusBadge.className = `px-2 py-0.5 rounded-full text-[10px] font-bold border ${badgeClass}`;
    dom.inspStatusBadge.textContent = statusText;
    dom.inspConfidence.textContent = aiData.confidence_percent;
    dom.inspTime.textContent = `${aiData.elapsed_ms} ms`;
    dom.inspDetectedIntent.textContent = `${aiData.intent_name} [${aiData.detected_intent}]`;

    // Preprocessing Step
    const prep = aiData.preprocessing || {};
    dom.inspRawText.textContent = prep.raw_text || '-';
    dom.inspCleanedText.textContent = prep.cleaned_text || '(kosong)';
    dom.inspNormalizedText.textContent = prep.normalized_text || '(kosong)';

    // Replacements Badges
    dom.inspReplacements.innerHTML = '';
    const reps = prep.replacements_applied || [];
    if (reps.length > 0) {
        reps.forEach(r => {
            const span = document.createElement('span');
            span.className = 'px-1.5 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 text-[10px] font-mono';
            span.textContent = `"${r.original}" → "${r.normalized}"`;
            dom.inspReplacements.appendChild(span);
        });
    } else {
        dom.inspReplacements.innerHTML = '<span class="text-slate-400 text-[10px] italic">Tidak ada singkatan/slang diganti</span>';
    }

    // Token Pills
    dom.inspTokens.innerHTML = '';
    const tokens = prep.filtered_tokens || prep.tokens || [];
    if (tokens.length > 0) {
        tokens.forEach(tok => {
            const span = document.createElement('span');
            span.className = 'px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 text-[10px] font-mono';
            span.textContent = tok;
            dom.inspTokens.appendChild(span);
        });
    } else {
        dom.inspTokens.innerHTML = '<span class="text-slate-400 text-[10px] italic">-</span>';
    }

    // Top 5 Ranking Bars
    dom.inspRankingContainer.innerHTML = '';
    const ranking = aiData.ranking || [];
    if (ranking.length > 0) {
        ranking.forEach((r, idx) => {
            const finalPct = Math.round(r.final_score * 100);
            const kwPct = Math.round(r.keyword_score * 100);
            const tfPct = Math.round(r.tfidf_score * 100);
            const isTop = idx === 0;

            const card = document.createElement('div');
            card.className = `p-2 rounded-lg border ${isTop ? 'bg-emerald-50/50 border-emerald-300' : 'bg-slate-50 border-slate-200'} space-y-1`;
            card.innerHTML = `
                <div class="flex items-center justify-between font-semibold text-[11px]">
                    <span class="text-slate-800">${idx + 1}. ${escapeHtml(r.name)}</span>
                    <span class="${isTop ? 'text-emerald-700 font-bold' : 'text-slate-600'} font-mono">${r.confidence_percent}</span>
                </div>
                <!-- Progress Bar Final Score -->
                <div class="w-full bg-slate-200 rounded-full h-1.5 overflow-hidden">
                    <div class="bg-gradient-to-r from-emerald-500 to-indigo-500 h-1.5 rounded-full transition-all duration-300" style="width: ${finalPct}%"></div>
                </div>
                <div class="flex items-center justify-between text-[10px] text-slate-400 font-mono pt-0.5">
                    <span>Keyword: ${kwPct}%</span>
                    <span>TF-IDF: ${tfPct}%</span>
                </div>
            `;
            dom.inspRankingContainer.appendChild(card);
        });
    }

    // Reason Text
    dom.inspReasonText.innerHTML = `
        <div class="font-medium text-slate-800 mb-1">Penjelasan Alur Keputusan:</div>
        <p class="text-slate-600">${escapeHtml(aiData.reason || '-')}</p>
    `;
}

// Reset Chat Percakapan
function resetChat() {
    dom.chatMessages.innerHTML = `
        <div class="flex items-start space-x-3 message-fade-in">
            <div class="w-8 h-8 rounded-full bg-gradient-to-tr from-brand-600 to-emerald-400 flex items-center justify-center text-white shrink-0 shadow-sm mt-0.5">
                <i data-lucide="bot" class="w-4 h-4"></i>
            </div>
            <div class="max-w-2xl bg-white rounded-2xl rounded-tl-sm p-4 shadow-sm border border-slate-200/80 space-y-2">
                <div class="flex items-center justify-between pb-1 border-b border-slate-100">
                    <span class="font-bold text-xs text-slate-800">RidwanStore Assistant</span>
                    <span class="text-[10px] text-slate-400">Percakapan Baru Dimulai</span>
                </div>
                <div class="text-sm text-slate-700 leading-relaxed space-y-2">
                    <p>Halo Kak! Percakapan telah direset. Selamat datang di <strong>RidwanStore AI</strong>. Silakan tanyakan seputar koleksi baju kemeja/dress, promo, skema cicilan 0%, ongkir, atau kebijakan retur toko kami!</p>
                </div>
                <div class="pt-2 flex flex-wrap gap-1.5">
                    <button class="quick-chip bg-emerald-600 text-white hover:bg-emerald-700 border border-emerald-600 font-semibold shadow-sm"
                            data-is-wa="true"
                            data-query="Chat WhatsApp CS">
                        <i data-lucide="message-circle" class="w-3.5 h-3.5 mr-1 inline"></i>
                        WA CS: 0896-6825-1739
                    </button>
                    <button class="quick-chip bg-slate-100 text-slate-700 hover:bg-slate-200 border border-slate-200"
                            data-query="Bagaimana syarat dan skema cicilan 0 persen untuk beli baju?">
                        💳 Skema Cicilan 0%
                    </button>
                    <button class="quick-chip bg-slate-100 text-slate-700 hover:bg-slate-200 border border-slate-200"
                            data-query="Mau lihat katalog baju kemeja dan dress wanita terbaru dong">
                        👗 Katalog Baju
                    </button>
                    <button class="quick-chip bg-slate-100 text-slate-700 hover:bg-slate-200 border border-slate-200"
                            data-query="ongkir k jkt brp hari sampe ya?">
                        🚚 Cek Ongkir
                    </button>
                </div>
            </div>
        </div>
    `;
    lucide.createIcons();
}

// Simulasi Cicilan Interaktif
async function updateSimulation() {
    const price = parseFloat(dom.simPrice.value) || 300000;
    const tenor = parseInt(dom.simTenor.value) || 3;
    const dpPercent = parseFloat(dom.simDp.value) || 0;

    try {
        const response = await fetch('/api/simulate-installment', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ price, tenor, dp_percent: dpPercent })
        });
        const data = await response.json();
        if (data.status === 'success') {
            const sim = data.simulation;
            dom.resMonthly.textContent = sim.monthly_formatted;
            dom.resDp.textContent = `${sim.dp_formatted} (${sim.dp_percent}%)`;
            dom.resRate.textContent = sim.interest_rate_percent === 0 ? '0% (Bebas Bunga)' : `${sim.interest_rate_percent}% / bln`;
            dom.resTotalInterest.textContent = sim.total_interest_formatted;
            dom.resTotalPayable.textContent = sim.total_payable_formatted;
        }
    } catch (err) {
        console.error('Gagal menghitung simulasi cicilan:', err);
    }
}

// Evaluator 27 Skenario Uji Sistem
async function runEvaluationSuite() {
    dom.btnRunEvaluation.disabled = true;
    dom.btnRunEvaluation.innerHTML = `
        <div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-1.5"></div>
        <span>Menjalankan 27 Pengujian...</span>
    `;

    try {
        const response = await fetch('/api/evaluate');
        const res = await response.json();
        if (res.status === 'success') {
            AppState.evaluationData = res.evaluation;
            renderEvaluationKPIs();
            renderEvaluationTable();
        }
    } catch (err) {
        alert("Gagal menjalankan evaluasi: " + err.message);
    } finally {
        dom.btnRunEvaluation.disabled = false;
        dom.btnRunEvaluation.innerHTML = `
            <i data-lucide="play" class="w-4 h-4 fill-current"></i>
            <span>Jalankan Ulang Semua Uji</span>
        `;
        lucide.createIcons();
    }
}

function renderEvaluationKPIs() {
    const ev = AppState.evaluationData;
    if (!ev) return;
    dom.evalTotal.textContent = ev.total_cases;
    dom.evalPassed.textContent = `${ev.passed_cases} / ${ev.total_cases}`;
    dom.evalAccuracy.textContent = `${ev.accuracy_percent}%`;
    dom.evalTime.textContent = `${ev.avg_elapsed_ms} ms`;
}

function renderEvaluationTable() {
    const ev = AppState.evaluationData;
    if (!ev || !ev.details) return;

    const filter = AppState.currentFilter;
    let filteredList = ev.details;

    if (filter === 'Normal Intent') {
        filteredList = ev.details.filter(d => d.category === 'Normal Intent');
    } else if (filter === 'Variasi') {
        filteredList = ev.details.filter(d => d.category.includes('Variasi'));
    } else if (filter === 'Pertanyaan Ambigu') {
        filteredList = ev.details.filter(d => d.category.includes('Ambigu'));
    } else if (filter === 'Fallback') {
        filteredList = ev.details.filter(d => d.category.includes('Fallback'));
    }

    dom.evalTableBody.innerHTML = '';
    filteredList.forEach(item => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-50 transition border-b border-slate-100';

        const isPass = item.passed;
        const passBadge = isPass
            ? `<span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                 ✓ PASS
               </span>`
            : `<span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800 border border-rose-200">
                 ✕ FAIL
               </span>`;

        tr.innerHTML = `
            <td class="p-3 font-mono font-semibold text-slate-500">${escapeHtml(item.id)}</td>
            <td class="p-3 font-medium text-slate-600">${escapeHtml(item.category)}</td>
            <td class="p-3 text-slate-800">
                <div class="font-medium">${escapeHtml(item.input || '[KOSONG / WHITESPACE]')}</div>
                <div class="text-[10px] text-slate-400 mt-0.5">${escapeHtml(item.reason || '')}</div>
            </td>
            <td class="p-3 font-mono text-slate-600">
                ${escapeHtml(item.expected_intent)}
                <div class="text-[10px] text-slate-400">(${escapeHtml(item.expected_status)})</div>
            </td>
            <td class="p-3 font-mono ${isPass ? 'text-emerald-700 font-semibold' : 'text-rose-700 font-semibold'}">
                ${escapeHtml(item.detected_intent)}
                <div class="text-[10px] text-slate-400">${item.confidence_percent} (${item.detected_status})</div>
            </td>
            <td class="p-3">${passBadge}</td>
        `;
        dom.evalTableBody.appendChild(tr);
    });
}

// Ambil Daftar 12 Intent untuk Modal Basis Pengetahuan
async function fetchIntentsList() {
    try {
        const response = await fetch('/api/intents');
        const res = await response.json();
        if (res.status === 'success') {
            dom.kbIntentsGrid.innerHTML = '';
            res.intents.forEach((item, idx) => {
                const card = document.createElement('div');
                card.className = 'p-3.5 bg-slate-50 border border-slate-200 rounded-xl space-y-1.5';
                card.innerHTML = `
                    <div class="flex items-center justify-between">
                        <span class="font-bold text-slate-900">${idx + 1}. ${escapeHtml(item.name)}</span>
                        <span class="font-mono text-[10px] bg-indigo-50 text-indigo-700 border border-indigo-200 px-1.5 py-0.5 rounded">${escapeHtml(item.id)}</span>
                    </div>
                    <p class="text-slate-600 text-[11px] leading-relaxed">${escapeHtml(item.description)}</p>
                    <div class="pt-1 flex flex-wrap gap-1">
                        ${item.sample_keywords.map(kw => `
                            <span class="px-1.5 py-0.5 rounded bg-white text-slate-600 border border-slate-200 text-[10px] font-mono">${escapeHtml(kw)}</span>
                        `).join('')}
                    </div>
                `;
                dom.kbIntentsGrid.appendChild(card);
            });
        }
    } catch (err) {
        console.error('Gagal mengambil daftar intent:', err);
    }
}

// Utility Escape HTML
function escapeHtml(text) {
    if (text === null || text === undefined) return '';
    return String(text)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}
