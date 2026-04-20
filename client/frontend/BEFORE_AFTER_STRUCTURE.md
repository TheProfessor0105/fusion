# Before / After Folder Structure

## Before (selected)
- src/
  - api/
    - Users.jsx
    - Roles.jsx
    - Mail.jsx
  - pages/
    - RoleManagementPages/
      - CreateCustomRolePage.jsx
      - EditUserRolePage.jsx
      - ManageRoleAccessPage.jsx
  - context/
    - axiosInstance.jsx

## After (selected)
- src/
  - pages/
    - RoleManagementPages/
      - CreateCustomRolePage.jsx  (uses RoleForm)
      - EditUserRolePage.jsx
      - ManageRoleAccessPage.jsx
  - components/
    - forms/
      - RoleForm.jsx
    - common/
      - LoadingSpinner.jsx
  - services/
    - api.js
    - rolesService.js
    - usersService.js
    - mailService.js
  - api/  (compatibility re-exports)
    - Roles.jsx
    - Users.jsx
    - Mail.jsx
  - utils/
    - helpers.js

This brings the project closer to the standard module frontend layout (pages/components/services/utils/styles).
