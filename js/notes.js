// Simple Notes System
let userNotes = [];
const NOTES_STORAGE_KEY = 'koda-notes';

/**
 * Initialize notes system
 */
function initializeNotes() {
    loadNotes();
    setupNotesEventListeners();
    setupTextSelection();
    renderNotes();
}

/**
 * Load notes from localStorage
 */
function loadNotes() {
    try {
        const saved = localStorage.getItem(NOTES_STORAGE_KEY);
        userNotes = saved ? JSON.parse(saved) : [];
    } catch (e) {
        console.error('Error loading notes:', e);
        userNotes = [];
    }
}

/**
 * Save notes to localStorage
 */
function saveNotes() {
    try {
        localStorage.setItem(NOTES_STORAGE_KEY, JSON.stringify(userNotes));
    } catch (e) {
        console.error('Error saving notes:', e);
    }
}

/**
 * Toggle notes panel visibility
 */
function toggleNotesPanel() {
    const panel = document.getElementById('notes-panel');
    if (!panel) return;
    
    const isHidden = panel.classList.contains('translate-x-full');
    if (isHidden) {
        panel.classList.remove('translate-x-full');
        panel.classList.add('translate-x-0');
    } else {
        panel.classList.add('translate-x-full');
        panel.classList.remove('translate-x-0');
    }
}

/**
 * Setup event listeners
 */
function setupNotesEventListeners() {
    const notesBtn = document.getElementById('notes-toolbar-btn');
    const closeBtn = document.getElementById('close-notes-btn');
    const addBtn = document.getElementById('add-note-btn');
    
    if (notesBtn) notesBtn.addEventListener('click', toggleNotesPanel);
    if (closeBtn) closeBtn.addEventListener('click', toggleNotesPanel);
    if (addBtn) addBtn.addEventListener('click', showAddNoteModal);
}

/**
 * Setup text selection in chat
 */
function setupTextSelection() {
    document.addEventListener('mouseup', handleTextSelection);
    document.addEventListener('keyup', handleTextSelection);
}

/**
 * Handle text selection
 */
function handleTextSelection() {
    const selection = window.getSelection();
    const selectedText = selection.toString().trim();

    if (selectedText && isSelectionInChatBubble(selection)) {
        showSelectionTooltip(selection, selectedText);
    } else {
        hideSelectionTooltip();
    }
}

/**
 * Check if selection is in chat bubble
 */
function isSelectionInChatBubble(selection) {
    try {
        const range = selection.getRangeAt(0);
        let element = range.commonAncestorContainer;

        if (element.nodeType === Node.TEXT_NODE) {
            element = element.parentElement;
        }

        while (element && element !== document.body) {
            if (element.classList && element.classList.contains('chat-bubble')) {
                return true;
            }
            element = element.parentElement;
        }
    } catch (e) {
        return false;
    }
    return false;
}

/**
 * Show tooltip for selected text
 */
function showSelectionTooltip(selection, selectedText) {
    hideSelectionTooltip();
    
    try {
        const range = selection.getRangeAt(0);
        const rect = range.getBoundingClientRect();

        const tooltip = document.createElement('div');
        tooltip.id = 'selection-tooltip';
        tooltip.className = 'fixed z-50 bg-slate-900 border-2 border-red-500 rounded-lg shadow-xl p-3 flex gap-2';
        tooltip.style.left = `${Math.max(10, rect.left + (rect.width / 2) - 100)}px`;
        tooltip.style.top = `${rect.top - 50}px`;

        const saveBtn = document.createElement('button');
        saveBtn.className = 'px-3 py-1 bg-red-600 text-white rounded text-sm font-semibold hover:bg-red-700 transition';
        saveBtn.textContent = '💾 Save';
        saveBtn.addEventListener('click', () => {
            quickSaveNote(selectedText);
            hideSelectionTooltip();
        });

        const appendBtn = document.createElement('button');
        appendBtn.className = 'px-3 py-1 bg-blue-600 text-white rounded text-sm font-semibold hover:bg-blue-700 transition';
        appendBtn.textContent = '➕ Append';
        appendBtn.addEventListener('click', () => {
            appendToNote(selectedText);
            hideSelectionTooltip();
        });

        tooltip.appendChild(saveBtn);
        tooltip.appendChild(appendBtn);
        document.body.appendChild(tooltip);
    } catch (e) {
        console.error('Error showing selection tooltip:', e);
    }
}

/**
 * Hide selection tooltip
 */
function hideSelectionTooltip() {
    const existing = document.getElementById('selection-tooltip');
    if (existing) {
        existing.remove();
    }
}

/**
 * Quick save note
 */
function quickSaveNote(selectedText) {
    const note = {
        id: Date.now().toString(),
        content: selectedText,
        timestamp: Date.now()
    };
    userNotes.push(note);
    saveNotes();
    renderNotes();
    showToast('✓ Note saved!', 'success');
    
    // Auto-open notes panel
    const panel = document.getElementById('notes-panel');
    if (panel && panel.classList.contains('translate-x-full')) {
        toggleNotesPanel();
    }
}

/**
 * Append to note
 */
function appendToNote(selectedText) {
    if (userNotes.length === 0) {
        quickSaveNote(selectedText);
        return;
    }

    const modal = document.createElement('div');
    modal.className = 'fixed inset-0 z-50 flex items-center justify-center bg-black/70';
    modal.innerHTML = `
        <div class="bg-slate-900 border-2 border-red-500 rounded-lg p-6 max-w-md w-full mx-4 shadow-2xl">
            <h3 class="text-xl font-bold text-white mb-4">Append to Note</h3>
            <select id="append-select" class="w-full bg-slate-800 text-white rounded p-2 mb-4 border border-slate-700">
                <option value="new">➕ New Note</option>
                ${userNotes.map(n => `<option value="${n.id}">${n.content.substring(0, 40)}...</option>`).join('')}
            </select>
            <div class="flex gap-2">
                <button onclick="this.closest('div').parentElement.remove()" class="flex-1 px-4 py-2 bg-slate-700 text-white rounded hover:bg-slate-600 transition">Cancel</button>
                <button onclick="confirmAppend('${selectedText.replace(/'/g, "\\'")}'" class="flex-1 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700 transition font-semibold">OK</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

/**
 * Confirm append
 */
function confirmAppend(selectedText) {
    const select = document.getElementById('append-select');
    const noteId = select.value;

    if (noteId === 'new') {
        quickSaveNote(selectedText);
    } else {
        const note = userNotes.find(n => n.id === noteId);
        if (note) {
            note.content += '\n---\n' + selectedText;
            note.timestamp = Date.now();
            saveNotes();
            renderNotes();
            showToast('✓ Text appended!', 'success');
        }
    }

    const modal = document.querySelector('.fixed.inset-0.z-50');
    if (modal) modal.remove();
}

/**
 * Render all notes
 */
function renderNotes() {
    const notesList = document.getElementById('notes-list');
    if (!notesList) return;

    notesList.innerHTML = '';

    if (userNotes.length === 0) {
        notesList.innerHTML = `
            <div class="flex flex-col items-center justify-center py-12 text-gray-400">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" class="w-16 h-16 stroke-current mb-4 opacity-50">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                </svg>
                <p class="text-sm font-semibold">No notes yet</p>
                <p class="text-xs">Highlight text to save</p>
            </div>
        `;
        return;
    }

    userNotes.forEach((note, index) => {
        const noteDiv = document.createElement('div');
        noteDiv.className = 'bg-slate-800 border border-slate-700 rounded-lg p-4 mb-3 hover:border-red-500 transition';

        const date = new Date(note.timestamp).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });

        const preview = note.content.substring(0, 80);
        const isLong = note.content.length > 80;

        noteDiv.innerHTML = `
            <div class="flex justify-between items-start mb-2">
                <span class="text-xs text-gray-400 font-semibold">${date}</span>
                <div class="flex gap-1">
                    <button onclick="editNote('${note.id}')" class="text-xs px-2 py-1 bg-blue-700 hover:bg-blue-600 text-white rounded transition">Edit</button>
                    <button onclick="deleteNote('${note.id}')" class="text-xs px-2 py-1 bg-red-700 hover:bg-red-600 text-white rounded transition">Delete</button>
                </div>
            </div>
            <p class="text-sm text-gray-100 break-words leading-relaxed">${preview}${isLong ? '...' : ''}</p>
        `;

        notesList.appendChild(noteDiv);
    });
}

/**
 * Show add note modal
 */
function showAddNoteModal() {
    const modal = document.createElement('div');
    modal.className = 'fixed inset-0 z-50 flex items-center justify-center bg-black/70';
    modal.innerHTML = `
        <div class="bg-slate-900 border-2 border-red-500 rounded-lg p-6 max-w-2xl w-full mx-4 shadow-2xl">
            <h3 class="text-2xl font-bold text-white mb-4">New Note</h3>
            <textarea id="new-note-content" placeholder="Enter your note..." class="w-full bg-slate-800 text-white rounded p-3 border border-slate-700 mb-4 h-48 resize-none focus:border-red-500 focus:outline-none"></textarea>
            <div class="flex gap-2">
                <button onclick="this.closest('div').parentElement.remove()" class="flex-1 px-4 py-2 bg-slate-700 text-white rounded hover:bg-slate-600 transition">Cancel</button>
                <button onclick="saveNewNote()" class="flex-1 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700 transition font-semibold">Save</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    document.getElementById('new-note-content').focus();
}

/**
 * Save new note
 */
function saveNewNote() {
    const content = document.getElementById('new-note-content').value.trim();
    if (!content) {
        showToast('Enter note content', 'error');
        return;
    }

    const note = {
        id: Date.now().toString(),
        content: content,
        timestamp: Date.now()
    };

    userNotes.push(note);
    saveNotes();
    renderNotes();
    document.querySelector('.fixed.inset-0').remove();
    showToast('✓ Note saved!', 'success');
}

/**
 * Edit a note
 */
function editNote(noteId) {
    const note = userNotes.find(n => n.id === noteId);
    if (!note) return;

    const modal = document.createElement('div');
    modal.className = 'fixed inset-0 z-50 flex items-center justify-center bg-black/70';
    modal.innerHTML = `
        <div class="bg-slate-900 border-2 border-red-500 rounded-lg p-6 max-w-2xl w-full mx-4 shadow-2xl">
            <h3 class="text-2xl font-bold text-white mb-4">Edit Note</h3>
            <textarea id="edit-content" class="w-full bg-slate-800 text-white rounded p-3 border border-slate-700 mb-4 h-48 resize-none focus:border-red-500 focus:outline-none">${note.content}</textarea>
            <div class="flex gap-2">
                <button onclick="this.closest('div').parentElement.remove()" class="flex-1 px-4 py-2 bg-slate-700 text-white rounded hover:bg-slate-600 transition">Cancel</button>
                <button onclick="saveEditNote('${noteId}')" class="flex-1 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700 transition font-semibold">Save</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    document.getElementById('edit-content').focus();
}

/**
 * Save edited note
 */
function saveEditNote(noteId) {
    const note = userNotes.find(n => n.id === noteId);
    if (!note) return;

    const content = document.getElementById('edit-content').value.trim();
    if (!content) {
        showToast('Note cannot be empty', 'error');
        return;
    }

    note.content = content;
    note.timestamp = Date.now();
    saveNotes();
    renderNotes();
    document.querySelector('.fixed.inset-0').remove();
    showToast('✓ Note updated!', 'success');
}

/**
 * Delete a note
 */
function deleteNote(noteId) {
    if (!confirm('Delete this note?')) return;
    
    userNotes = userNotes.filter(n => n.id !== noteId);
    saveNotes();
    renderNotes();
    showToast('✓ Note deleted', 'info');
}

/**
 * Show toast message
 */
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `fixed top-4 right-4 z-40 px-4 py-2 rounded-lg text-white font-semibold ${
        type === 'success' ? 'bg-green-600' : type === 'error' ? 'bg-red-600' : 'bg-blue-600'
    }`;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => toast.remove(), 3000);
}
