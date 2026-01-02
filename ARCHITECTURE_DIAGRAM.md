# Code Snippet System - Architecture Diagram

## System Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER INTERFACE                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Input Area                          Right Toolbar              │
│  ┌──────────────────────────┐       ┌──────────────┐            │
│  │ [Ask me anything...    ] │       │    [Code]    │ ← Code Mode│
│  │ [📎 Attach] [Send ▶️]  │       │  [Attachment]│            │
│  └──────────────────────────┘       │   [Search]   │            │
│                                     └──────────────┘            │
│  Chat Container                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ [User Message]                                           │   │
│  │                                                          │   │
│  │ [AI Response] 🤖 Koda AI                                │   │
│  │ ┌─────────────────────────────────────────────┐         │   │
│  │ │ PYTHON            ┌───────────────────────┐ │         │   │
│  │ │                   │ Copy ❌→ ✓ → Code 🔴 │ │         │   │
│  │ │ def hello():      └───────────────────────┘ │         │   │
│  │ │   print("Hi")                              │         │   │
│  │ │                                            │         │   │
│  │ └─────────────────────────────────────────────┘         │   │
│  │                                                          │   │
│  │ ┌─────────────────────────────────────────────┐         │   │
│  │ │ JAVASCRIPT        ┌───────────────────────┐ │         │   │
│  │ │                   │ Copy ❌→ ✓ → Code 🔴 │ │         │   │
│  │ │ console.log("Hi") └───────────────────────┘ │         │   │
│  │ │                                            │         │   │
│  │ └─────────────────────────────────────────────┘         │   │
│  │                                                          │   │
│  │ ┌─────────────────────────────────────────────┐         │   │
│  │ │ 📋 Copy All Code (2 blocks)                │ ← Multi │   │
│  │ └─────────────────────────────────────────────┘         │   │
│  │                                                          │   │
│  │ [📋 Copy Response] ← Copy entire message               │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Processing Pipeline

```
┌──────────────────┐
│ User Types Code  │
│    Request       │
└────────┬─────────┘
         │
         ▼
┌──────────────────────────────┐
│ Is Code Mode Active?         │
│  Yes: Apply code prompt      │
│  No: Apply normal prompt     │
└────────┬─────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│ AI Generates Response                    │
│ (Streaming from Grok API)                │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│ Marked.js Parses Markdown                │
│ Convert ``` blocks to <pre><code>       │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│ Streaming Complete                       │
│ Remove typing indicator                  │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│ processCodeBlocks() - Enhancement       │
│ For each <pre> block:                    │
│  1. Extract language & code              │
│  2. Create wrapper div                   │
│  3. Add header (badge + copy btn)        │
│  4. Add formatted code area              │
│  5. Replace original element             │
│                                          │
│ If 2+ blocks:                            │
│  - Generate "Copy All" button            │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│ User Sees Beautiful Code Artifacts       │
│ Ready to Copy!                           │
└──────────────────────────────────────────┘
```

## Code Artifact Structure

```
Code Artifact (wrapper div)
│
├─ Code Header
│  ├─ Language Badge (left)
│  │  └─ Text: "PYTHON" (red, monospace)
│  │
│  └─ Copy Button (right)
│     ├─ SVG Icon (copy symbol)
│     ├─ Text: "Copy" → "Copied!" → "Copy"
│     └─ Color: Red (🔴) → Green (🟢) → Red (🔴)
│
└─ Code Content
   ├─ Pre-formatted display
   ├─ Dark background (rgba(0,0,0,0.8))
   ├─ Monospace font (Menlo/Monaco)
   ├─ Auto-scrollable for long code
   └─ Text preserved exactly
```

## User Interaction Flows

### Flow 1: Single Code Block

```
User Ask
   ↓
AI Response (1 code block)
   ↓
Display:
┌────────────────────────────┐
│ LANGUAGE  [Copy Button 🔴] │
├────────────────────────────┤
│ code here...               │
└────────────────────────────┘
   ↓
User Clicks "Copy"
   ↓
Button Changes: 🔴 → [✓ Copied!] 🟢
   ↓
(2 seconds)
   ↓
Button Resets: 🟢 → [Copy] 🔴
   ↓
Toast: "✓ Code copied to clipboard!"
   ↓
User Pastes: Ctrl+V
```

### Flow 2: Multiple Code Blocks

```
User Ask
   ↓
AI Response (3 code blocks)
   ↓
Display:
┌────────────────────────────┐
│ PYTHON    [Copy Button 🔴] │
├────────────────────────────┤
│ code 1...                  │
└────────────────────────────┘
┌────────────────────────────┐
│ JAVASCRIPT [Copy Button 🔴]│
├────────────────────────────┤
│ code 2...                  │
└────────────────────────────┘
┌────────────────────────────┐
│ GO        [Copy Button 🔴] │
├────────────────────────────┤
│ code 3...                  │
└────────────────────────────┘
    ↓
├─────────────────────────────────┐
│ 📋 Copy All Code (3 blocks)     │
└─────────────────────────────────┘
    ↓
User Clicks "Copy All Code"
    ↓
All 3 blocks combined with newlines
    ↓
Button Changes: [Copy All] → [✓ Copied All!]
    ↓
Toast: "✓ Code copied to clipboard!"
```

### Flow 3: Code Mode

```
User Clicks `</>` Button
    ↓
Button State Changes:
│ Before: Normal (white text)
│ After:  Active (red background) 🔴
    ↓
Toast: "💻 Code Mode Activated"
    ↓
System Prompt Updated:
│ "You are an expert coding assistant..."
│ "Always provide well-formatted code blocks"
│ "Include usage examples"
    ↓
User: "Write a Python sort function"
    ↓
AI Responds with:
│ Explanation + Production Code
│ Usage Examples
│ Error Handling
│ Docstring
    ↓
User Gets Better Code! ✨
```

## Button State Machine

### Copy Button States

```
┌─────────┐
│ Initial │ "Copy" (🔴 Red)
└────┬────┘
     │ (User clicks)
     ▼
┌──────────┐
│ Copying  │ "Copied!" (🟢 Green)
└────┬─────┘
     │ (2 seconds pass)
     ▼
┌─────────┐
│ Done    │ "Copy" (🔴 Red)
└─────────┘
```

### Error States

```
┌─────────┐
│ Initial │ "Copy" (🔴 Red)
└────┬────┘
     │ (Clipboard error)
     ▼
┌────────┐
│ Error  │ "Error" (🔴 Red)
└────┬───┘
     │ (2 seconds)
     ▼
┌─────────┐
│ Reset   │ "Copy" (🔴 Red)
└─────────┘
```

## Data Flow - Copy Operation

```
Code Content
    │
    ├─ .textContent extraction
    │
    ├─ Clipboard API
    │  └─ navigator.clipboard.writeText()
    │
    ├─ Success Path:
    │  ├─ Button feedback (green)
    │  ├─ Toast notification
    │  └─ Browser clipboard updated
    │
    └─ Error Path:
       ├─ Error logged to console
       ├─ Button shows "Error"
       └─ User can try again
```

## Integration Points

### In Chat System

```
sendMessage()
    │
    ├─ Check code mode
    ├─ Build message
    └─ Call API
         │
         ├─ Stream response
         ├─ Parse with Marked.js
         │
         └─ When complete:
            └─ processCodeBlocks()
               └─ Enhance display
```

### Response Enhancement

```
Response HTML (from Marked.js)
    │
    └─ Contains <pre><code> blocks
       │
       └─ processCodeBlocks(container)
          │
          ├─ Find all <pre> tags
          ├─ Extract code content
          ├─ Create enhanced wrapper
          ├─ Add language badge
          ├─ Add copy button
          └─ Replace original
             │
             └─ Display enhanced
```

## Color Scheme

- **Primary Red**: #DC143C (Button, badge)
- **Bright Red**: #FF1744 (Hover state)
- **Success Green**: #4CAF50 (Copied state)
- **Dark Background**: rgba(0,0,0,0.8) (Code area)
- **Border Red**: rgba(220, 20, 60, 0.3) (Artifact border)

## Responsive Design

```
Desktop (>768px)
│
├─ Code blocks: Full width
├─ Copy button: Always visible
├─ Font: 13px monospace
└─ Padding: 12px

Mobile (<768px)
│
├─ Code blocks: Full width minus padding
├─ Copy button: Simplified (smaller SVG)
├─ Font: 12px monospace (adjusted)
└─ Padding: 8px

Touch Device Considerations
├─ Larger touch targets (44x44px minimum)
├─ Long press alternatives
├─ Toast positioned for visibility
└─ Smooth transitions for feedback
```

---

This architecture provides a seamless, intuitive experience for developers to copy and use generated code directly from the chat interface.
