# Frontend Refactoring Report

## Summary
This refactor centralizes API communication, extracts reusable UI components, and standardizes parts of the Role Management frontend without changing behavior or UI.

## Issues Identified
- F1: Hard-coded base URLs and direct `axios` usage in page components (multiple pages).
- F2: API calls scattered between `src/pages/*` and `src/api/*` (inconsistent centralization).
- F3: Duplicate form/table UI and repeated small UI logic across Role pages.

## Refactoring Plan
1. Centralize an axios instance in `src/services/api.js` (use `VITE_BACKEND_URL`).
2. Create service modules under `src/services/` (roles, users, mail) to host API calls.
3. Update `src/api/*` to re-export service functions for backward compatibility.
4. Extract reusable UI components into `src/components/` (forms, common).
5. Add small `src/utils/helpers.js` for shared helpers.
6. Keep all changes behavior-preserving; do not change payloads or endpoints.

## Changes Implemented
- Added `src/services/api.js` — centralized axios instance with interceptor.
- Added `src/services/rolesService.js`, `src/services/usersService.js`, `src/services/mailService.js`.
- Updated `src/api/Roles.jsx`, `src/api/Users.jsx`, `src/api/Mail.jsx` to re-export service functions.
- Updated Role pages to use `rolesService` functions (`CreateCustomRolePage.jsx`, `EditUserRolePage.jsx`, `ManageRoleAccessPage.jsx`).
- Extracted `RoleForm.jsx` into `src/components/forms/` and `LoadingSpinner.jsx` into `src/components/common/`.
- Added `src/utils/helpers.js` (date formatting).

## Files Changed/Added (high level)
- Added: `src/services/api.js`, `src/services/rolesService.js`, `src/services/usersService.js`, `src/services/mailService.js`
- Added: `src/components/forms/RoleForm.jsx`, `src/components/common/LoadingSpinner.jsx`
- Added: `src/utils/helpers.js`
- Modified: `src/api/*.jsx` (re-exports), `src/pages/RoleManagementPages/*` (use services and extracted components), `src/context/axiosInstance.jsx` (use env var fallback)

## Notes on API alignment
- The service functions call the same endpoints and expect the same payloads/responses as before. Where page code previously built URLs manually, the service functions now use the centralized `api` baseURL. Ensure `VITE_BACKEND_URL` is set in environment when deploying.

## Next recommended steps (optional)
1. Migrate other modules/pages that still import `axios` directly (if any remain).
2. Consolidate styles into `src/styles/module.css` per the standard.
3. Extract tables into `components/tables/` for reuse across modules.
4. Run full integration tests against the backend to validate all endpoints.
