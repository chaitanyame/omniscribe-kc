# OmniScribe UX Redesign Plan

## Executive Summary

The current frontend implementation does not match the provided wireframe designs. The primary issues are:
1. **Inconsistent icon usage** - Mix of Lucide and Material Symbols icons (wireframes use only Material Symbols)
2. **Landing page completely different** - Uses purple gradient instead of wireframe design
3. **Design inconsistencies** across all pages

## Design System Specifications (from Wireframes)

### Color Palette
```css
Primary: #135bec
Background Light: #f6f6f8
Background Dark: #101622
Surface Light: #ffffff
Surface Dark: #1e293b
Text Main Light: #0d121b
Text Main Dark: #ffffff
Text Secondary Light: #4f5b6e
Text Secondary Dark: #9ca3af
Border Light: #e7ebf3
Border Dark: #2a3447
```

### Typography
- Font Family: Inter (display)
- Font Weights: 400, 500, 600, 700, 800

### Border Radius
- Default: 0.25rem (4px)
- lg: 0.5rem (8px)
- xl: 0.75rem (12px)
- full: 9999px

### Icons
- **Only Material Symbols Outlined** should be used throughout
- No Lucide icons
- Font: Material Symbols Outlined (wght,FILL@100..700,0..1)

## Page-by-Page Analysis

### 1. Landing Page (`/app/page.tsx`)
**Current Issues:**
- Uses purple gradient background (`from-slate-900 via-purple-900 to-slate-900`)
- Uses emoji icons instead of Material Symbols
- Completely different layout and design

**Required Changes:**
- Implement wireframe design from `wireframes/omniscribe_landing_page/code.html`
- Use Material Symbols icons
- Match color scheme exactly (#135bec primary, #f6f6f8 background)
- Two-column layout with brand/visual on left and sign-up form on right
- Include testimonial section

### 2. Login Page (`/app/login/page.tsx`)
**Status:** ✓ Matches wireframe (uses Material Symbols)

**No changes needed**

### 3. Dashboard Page (`/app/dashboard/page.tsx`)
**Current Issues:**
- Uses Lucide icons: FolderOpen, School, Group, Mic, Tag, Star, Search, Plus, MoreVertical, Calendar, Clock, Settings
- Should use Material Symbols only

**Required Changes:**
Replace all Lucide icons with Material Symbols:
- FolderOpen → `<span class="material-symbols-outlined">folder_open</span>`
- School → `<span class="material-symbols-outlined">school</span>`
- Group → `<span class="material-symbols-outlined">groups</span>`
- Mic → `<span class="material-symbols-outlined">mic</span>`
- Tag → `<span class="material-symbols-outlined">label</span>`
- Star → `<span class="material-symbols-outlined">star</span>`
- Search → `<span class="material-symbols-outlined">search</span>`
- Plus → `<span class="material-symbols-outlined">add</span>`
- MoreVertical → `<span class="material-symbols-outlined">more_vert</span>`
- Calendar → `<span class="material-symbols-outlined">calendar_today</span>`
- Clock → `<span class="material-symbols-outlined">schedule</span>`
- Settings → `<span class="material-symbols-outlined">settings</span>`

### 4. New Recording Page (`/app/record/new/page.tsx`)
**Current Issues:**
- Uses Lucide icons: Mic, Upload, ArrowLeft
- Should use Material Symbols only

**Required Changes:**
Replace all Lucide icons with Material Symbols:
- Mic → `<span class="material-symbols-outlined">mic</span>`
- Upload → `<span class="material-symbols-outlined">upload_file</span>`
- ArrowLeft → `<span class="material-symbols-outlined">arrow_back</span>`

### 5. Recording Detail Page (`/app/record/[id]/page.tsx`)
**Current Issues:**
- Uses Lucide icons: ArrowLeft, Edit, Download, CheckCircle, RefreshCw, ClipboardList, Check
- Should use Material Symbols only

**Required Changes:**
Replace all Lucide icons with Material Symbols:
- ArrowLeft → `<span class="material-symbols-outlined">arrow_back</span>`
- Edit → `<span class="material-symbols-outlined">edit</span>`
- Download → `<span class="material-symbols-outlined">download</span>`
- CheckCircle → `<span class="material-symbols-outlined">check_circle</span>`
- RefreshCw → `<span class="material-symbols-outlined">refresh</span>`
- ClipboardList → `<span class="material-symbols-outlined">checklist</span>`
- Check → `<span class="material-symbols-outlined">check</span>`

### 6. Settings Page (`/app/settings/page.tsx`)
**Current Issues:**
- Uses Lucide icons: User, Moon, Sun, Monitor, Trash2
- Should use Material Symbols only

**Required Changes:**
Replace all Lucide icons with Material Symbols:
- User → `<span class="material-symbols-outlined">person</span>`
- Sun → `<span class="material-symbols-outlined">light_mode</span>`
- Moon → `<span class="material-symbols-outlined">dark_mode</span>`
- Monitor → `<span class="material-symbols-outlined">desktop_windows</span>`
- Trash2 → `<span class="material-symbols-outlined">delete</span>`

### 7. Sign Up Page (`/app/signup/page.tsx`)
**Status:** Needs to be checked

**Required Action:**
- Review and ensure it matches wireframe from `wireframes/omniscribe_sign_up_page/code.html`
- Use Material Symbols only

## Implementation Plan

### Phase 1: Icon Migration (High Priority)
1. Remove Lucide React dependency
2. Create icon component library using Material Symbols
3. Update all pages to use Material Symbols
4. Test icon rendering across all pages

### Phase 2: Landing Page Redesign (High Priority)
1. Implement wireframe design exactly
2. Two-column layout with brand visual
3. Sign-up form with social login
4. Testimonial section
5. Responsive design

### Phase 3: Design Consistency (Medium Priority)
1. Verify color scheme across all pages
2. Check typography consistency
3. Ensure spacing matches wireframes
4. Test dark mode implementation
5. Verify responsive breakpoints

### Phase 4: Component Library (Low Priority)
1. Extract reusable components from wireframes
2. Create consistent button components
3. Create form input components
4. Create card components
5. Document design tokens

## File Changes Required

### Files to Modify
1. `frontend/src/app/page.tsx` - Complete redesign
2. `frontend/src/app/dashboard/page.tsx` - Icon replacements
3. `frontend/src/app/record/new/page.tsx` - Icon replacements
4. `frontend/src/app/record/[id]/page.tsx` - Icon replacements
5. `frontend/src/app/settings/page.tsx` - Icon replacements
6. `frontend/src/app/signup/page.tsx` - Review and update if needed

### Files to Create
1. `frontend/src/components/icons/IconLibrary.tsx` - Material Symbols wrapper
2. `frontend/src/components/ui/Button.tsx` - Consistent button component
3. `frontend/src/components/ui/Input.tsx` - Consistent input component
4. `frontend/src/components/ui/Card.tsx` - Consistent card component
5. `frontend/src/lib/design-tokens.ts` - Design system constants

### Dependencies to Update
- Remove: `lucide-react`
- Keep: Material Symbols (already included via Google Fonts)

## Success Criteria

1. ✓ All pages use Material Symbols icons only
2. ✓ Landing page matches wireframe design exactly
3. ✓ Color scheme consistent across all pages (#135bec primary)
4. ✓ Typography matches wireframes (Inter font)
5. ✓ Spacing and layout match wireframes
6. ✓ Dark mode works correctly
7. ✓ Responsive design matches wireframe breakpoints
8. ✓ No Lucide icons in codebase

## Next Steps

1. Review this plan with the user
2. Switch to Code mode to implement changes
3. Start with Phase 1 (Icon Migration)
4. Proceed to Phase 2 (Landing Page Redesign)
5. Complete Phase 3 (Design Consistency)
6. Optional: Phase 4 (Component Library)
