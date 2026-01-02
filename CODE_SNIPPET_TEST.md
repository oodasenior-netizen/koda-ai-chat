# Code Snippet Artifact System - Test Guide

## Features Implemented

### 1. **Code Artifact Rendering**
- Beautiful code blocks with language indicators
- Dark theme with syntax highlighting support
- Rounded corners with red accent borders
- Responsive and scrollable for long code

### 2. **Copy Functionality**
- Individual copy button for each code block
  - Click to copy the entire code snippet
  - Visual feedback: changes to green "✓ Copied!" for 2 seconds
  - Smooth transitions and hover effects

- "Copy All Code" button for multiple blocks
  - Only appears when 2+ code blocks exist
  - Copies all code blocks separated by newlines
  - Shows block count: e.g., "📋 Copy All Code (3 blocks)"

### 3. **Code Mode Integration**
- Click the `</>` button in the toolbar to activate Code Mode
- AI system prompt optimized for code generation
- Button shows visual feedback when activated
- Placeholder text updates to "Ask for code..."

### 4. **Streaming Support**
- Code blocks are processed after streaming completes
- No visual glitches during streaming
- Proper cleanup and enhancement of formatted code

## How to Test

### Test 1: Simple Code Block Copy
1. Ask the AI: "Write a Python function that returns Hello World"
2. Wait for response
3. Click the red "Copy" button in the code block header
4. Paste in a text editor (Ctrl+V)
5. Verify the code copied correctly

### Test 2: Multiple Code Blocks
1. Ask the AI: "Show me three different Hello World examples: Python, JavaScript, and Go"
2. Wait for response with multiple code blocks
3. Verify "📋 Copy All Code (3 blocks)" button appears
4. Click it and paste - should have all 3 examples separated by blank lines

### Test 3: Code Mode
1. Click the `</>` button in the right toolbar
2. Button should highlight with red background
3. Ask for code: "Create a function to calculate factorial"
4. AI should respond with well-formatted, production-ready code

### Test 4: Visual Feedback
1. Generate code response
2. Click "Copy" button
3. Button should change to green with checkmark
4. After 2 seconds, returns to red
5. Toast notification says "✓ Code copied to clipboard!"

### Test 5: Copy Response Button
1. Get any AI response with text
2. At the bottom of the message, find "Copy Response" button
3. Click it to copy the entire text response
4. Verify all text is copied

## Code Structure

### Key Files
- `index.html` - Main file with all code block logic

### Key Functions
- `processCodeBlocks(container)` - Enhances markdown code blocks with copy buttons
- `copyToClipboard(text, button)` - Handles clipboard operations with visual feedback
- `addCopyButtons(bubble, role)` - Adds copy buttons to AI responses

### CSS Classes
- `.code-artifact` - Wrapper for enhanced code blocks
- `.code-header` - Header with language badge and copy button
- `.code-content` - Pre-formatted code display area
- `.copy-code-btn` - Individual code block copy button
- `.copy-all-code-btn` - Copy all blocks button

## Troubleshooting

### Code blocks not showing copy buttons?
- Ensure the AI response contains markdown code blocks (triple backticks)
- Check browser console for JavaScript errors
- Make sure streaming has completed

### Copy not working?
- Check if browser supports Clipboard API (modern browsers only)
- Ensure site is served over HTTPS or localhost
- Check browser permissions for clipboard access

### Multiple code blocks button not appearing?
- Make sure response contains at least 2 separate code blocks
- Each code block should be in its own ```language``` block

## Browser Support
- Chrome/Edge 63+
- Firefox 63+
- Safari 13.1+
- All modern browsers with Clipboard API support
