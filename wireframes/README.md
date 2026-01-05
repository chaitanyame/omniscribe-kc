# OmniScribe - UI Wireframes

## Overview
This folder contains HTML wireframes for all OmniScribe frontend pages. Each wireframe shows the layout, component placement, and state variations.

## Pages & Components

### 1. Landing Page (/)
- **File**: `omniscribe_landing_page/code.html`
- **Purpose**: Marketing page, login/signup links
- **Key Components**: Hero section, CTA buttons, Feature list
- **States**: Default (unauthenticated)

### 2. Login Page (/login)
- **File**: `omniscribe_login_page/code.html`
- **Purpose**: Email/Google OAuth authentication
- **Key Components**: Email input, Google OAuth button, Password field
- **States**: Default, Loading (during auth), Error (invalid creds)

### 3. Sign Up Page (/sign-up)
- **File**: `omniscribe_sign_up_page/code.html`
- **Purpose**: User registration
- **Key Components**: Email input, Password field, Confirm password, Submit button
- **States**: Default, Loading, Error, Success

### 4. Dashboard (/dashboard)
- **File**: `omniscribe_dashboard/code.html`
- **Purpose**: List of user's recordings
- **Key Components**: Recording cards (title, date, template, status), "New Recording" button
- **States**: Default (with recordings), Empty state (no recordings), Loading
- **Responsive**: Mobile (1 column), Tablet (2 columns), Desktop (3+ columns)

### 5. Recording Page (/record)
- **File**: `recording_page_-_before_record_1/code.html` (Initial state)
- **File**: `recording_page_-_during_record/code.html` (Recording state)
- **File**: `recording_page_-_after_record/code.html` (Post-recording state)
- **Purpose**: Audio recording interface
- **Key Components**: 
  - Template selector (dropdown)
  - Microphone permission prompt
  - Waveform visualization
  - Timer (mm:ss)
  - Start/Stop buttons
  - Upload progress bar
  - Status badge
- **States**:
  1. **Before Recording (Initial)**: Template selector visible, Start Recording button ready
  2. **Before Recording (Ready)**: Template selected, Start Recording button active
  3. **During Recording**: Waveform animating, timer running, Stop button active
  4. **After Recording**: Review controls visible, Upload button active, Delete/Retry options

### 6. Recording View (/recordings/{id})
- **File**: `recording_page_-_before_record_2/code.html`
- **Purpose**: View transcript and AI insights
- **Key Components**: 
  - Transcript with timestamps
  - Insights panel (summary, key points, action items)
  - Export buttons (copy, Markdown, PDF)
  - Template name
  - Creation date
- **States**: Default (loaded), Loading (generating insights), Error (transcription failed)

### 7. Settings Page (/settings)
- **File**: `omniscribe_settings_page/code.html`
- **Purpose**: User preferences and account management
- **Key Components**: 
  - Theme toggle (dark/light)
  - Default template selector
  - Delete account button
  - Logout button
- **States**: Default, Saving, Confirmation dialogs

## Design System

### Colors
- Primary: Teal (#2180E0 or system color)
- Success: Green
- Error: Red
- Background: Light/Dark (theme-aware)
- Text: High contrast

### Typography
- Headings: Bold, large sizes
- Body: Regular weight, readable line height
- Code/Transcripts: Monospace font

### Layout
- Max-width: 1200px
- Padding: 16px-24px
- Gap between elements: 8px-16px
- Responsive breakpoints:
  - Mobile: < 640px
  - Tablet: 640px - 1024px
  - Desktop: > 1024px

### Components

| Component | Purpose | States |
|-----------|---------|--------|
| AudioRecorder | Record audio with waveform | idle, recording, stopped, uploading |
| UploadProgress | Show upload percentage | 0-100%, paused, failed |
| TemplateSelector | Choose analysis template | closed, open, selected |
| TranscriptViewer | Display transcript + timestamps | loading, loaded, error |
| InsightsPanel | Show AI-generated insights | loading, loaded, error |
| StatusBadge | Show current status | uploading, transcribing, completed, failed |
| ExportButtons | Export options | copy, markdown, pdf |

## Implementation Notes

1. **Responsive Design**: All pages must work on mobile (320px), tablet (768px), and desktop (1200px)
2. **Accessibility**: Include proper ARIA labels, semantic HTML, keyboard navigation
3. **Dark Mode**: All pages must support dark/light theme toggle
4. **Loading States**: Show spinners/skeletons during async operations
5. **Error States**: Display user-friendly error messages with retry options
6. **Animations**: Keep animations subtle (200-300ms transitions)
7. **Mobile-First**: Design for mobile first, then enhance for larger screens

## Next Steps

1. Use these wireframes as reference during Phase 3B (Clarification)
2. During Phase 4 (Planning), map wireframes to React components
3. During Phase 8 (Implementation), match component implementation to wireframe designs
4. Update wireframes if requirements change during clarification phase

