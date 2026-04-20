import { useAuth } from "../../context/AuthContext";
import { Navigate } from "react-router-dom";

const normalizeRole = (value = "") => String(value).trim().toLowerCase().replace(/[-\s]+/g, "_");
const SUPER_ADMIN_ALIASES = new Set(["super_admin", "system_admin", "admin"]);

const RequireAuth = ({children, requireRoleManagement = false})=>{
    const {isAuthenticated, activeRole, assignedRoles, moduleAccess } = useAuth();

    const roleNames = [
        activeRole,
        ...(Array.isArray(assignedRoles) ? assignedRoles : []),
    ]
        .map((role) => {
            if (typeof role === "string") return role;
            if (role && typeof role === "object" && role.name) return role.name;
            return "";
        })
        .map(normalizeRole)
        .filter(Boolean);

    const hasSuperAdminRole = roleNames.some((role) => SUPER_ADMIN_ALIASES.has(role));
    const hasRoleManagementModuleAccess = Boolean(
        moduleAccess?.manage_role_access || moduleAccess?.edit_role || moduleAccess?.create_custom_role,
    );
    const hasRoleManagementAccess = hasSuperAdminRole || hasRoleManagementModuleAccess;

    if(!isAuthenticated ){
        return <Navigate to="/login/" replace />
    }

    if (requireRoleManagement && !hasRoleManagementAccess) {
        return <Navigate to="/UserDirectory" replace />
    }

    return children;
};

export default RequireAuth;