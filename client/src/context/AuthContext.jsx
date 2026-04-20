import React, {createContext, useState, useContext, useEffect} from "react";

const AuthContext = createContext();

const SESSION_TIMEOUT = 30*60*1000;

export const AuthProvider = ({children}) =>{
    const initialAuthState = Boolean(localStorage.getItem("isAuthenticated"));
    const [isAuthenticated, setIsAuthenticated] = useState(initialAuthState);
    const [sessionUser, setSessionUser] = useState(localStorage.getItem("sessionUser") || "");
    const [activeRole, setActiveRole] = useState(localStorage.getItem("activeRole") || "");
    const [assignedRoles, setAssignedRoles] = useState(() => {
      try {
        const raw = localStorage.getItem("assignedRoles");
        const parsed = raw ? JSON.parse(raw) : [];
        return Array.isArray(parsed) ? parsed : [];
      } catch {
        return [];
      }
    });
    const [moduleAccess, setModuleAccess] = useState(() => {
      try {
        const raw = localStorage.getItem("moduleAccess");
        const parsed = raw ? JSON.parse(raw) : {};
        return parsed && typeof parsed === "object" ? parsed : {};
      } catch {
        return {};
      }
    });
    
    useEffect(()=>{
      const checkSession = () =>{
        const sessionStart = localStorage.getItem("sessionStart");
        if(sessionStart){
          const sessionAge = Date.now() - parseInt(sessionStart);
          if(sessionAge > SESSION_TIMEOUT){
            logout();
          }
          else{
            setIsAuthenticated(true);
          }
        }
      };

      const handleStorageChange = (event) => {
        if (event.key === "isAuthenticated" && event.newValue === null) {
          setIsAuthenticated(false);
        }
        if (event.key === "sessionUser") {
          setSessionUser(event.newValue || "");
        }
        if (event.key === "activeRole") {
          setActiveRole(event.newValue || "");
        }
      };

      const handleUnload = () => {
        logout();
      };
    
      window.addEventListener("storage", handleStorageChange);
      // window.addEventListener("beforeunload", handleUnload);

      
      const interval = setInterval(checkSession, 60000);

      const resetSession =()=>{
        localStorage.setItem("sessionStart", Date.now().toString());
      };

      document.addEventListener("click", resetSession);
      document.addEventListener("mousemove", resetSession);
      document.addEventListener("keypress", resetSession);
      
      return ()=> {
        clearInterval(interval);
        document.removeEventListener("click", resetSession);
        document.removeEventListener("mousemove", resetSession);
        document.removeEventListener("keypress", resetSession);
        window.removeEventListener("storage", handleStorageChange);
        // window.removeEventListener("beforeunload", handleUnload);
      };
    }, []);

    const login = (userPayload = {}) => {
        const username =
          String(
            userPayload?.username ||
            userPayload?.user?.username ||
            userPayload?.email ||
            "",
          ).trim();

        setIsAuthenticated(true);
        localStorage.setItem("isAuthenticated", "true");
        localStorage.setItem("sessionStart", Date.now().toString());

        if (username) {
          setSessionUser(username);
          localStorage.setItem("sessionUser", username);
        }

        const initialRoles = Array.isArray(userPayload?.assigned_roles)
          ? userPayload.assigned_roles
          : Array.isArray(userPayload?.roles)
            ? userPayload.roles
            : userPayload?.role
              ? [String(userPayload.role).trim().toLowerCase()]
              : [];

        const initialActiveRole =
          String(userPayload?.active_role || userPayload?.role || initialRoles[0] || "").trim().toLowerCase();

        if (initialRoles.length > 0) {
          setAssignedRoles(initialRoles);
          localStorage.setItem("assignedRoles", JSON.stringify(initialRoles));
        }
        if (initialActiveRole) {
          setActiveRole(initialActiveRole);
          localStorage.setItem("activeRole", initialActiveRole);
        }

        if (userPayload?.modules && typeof userPayload.modules === "object") {
          setModuleAccess(userPayload.modules);
          localStorage.setItem("moduleAccess", JSON.stringify(userPayload.modules));
        }
      };

      const updateRoleSession = ({ role = "", roles = [], modules = {} }) => {
        const normalizedRole = String(role || "").trim().toLowerCase();
        if (normalizedRole) {
          setActiveRole(normalizedRole);
          localStorage.setItem("activeRole", normalizedRole);
        }

        if (Array.isArray(roles)) {
          setAssignedRoles(roles);
          localStorage.setItem("assignedRoles", JSON.stringify(roles));
        }

        if (modules && typeof modules === "object") {
          setModuleAccess(modules);
          localStorage.setItem("moduleAccess", JSON.stringify(modules));
        }
      };

      const logout = () => {
        setIsAuthenticated(false);
        setSessionUser("");
        setActiveRole("");
        setAssignedRoles([]);
        setModuleAccess({});
        localStorage.clear();
      };

    return (
        <AuthContext.Provider
          value={{
            isAuthenticated,
            sessionUser,
            activeRole,
            assignedRoles,
            moduleAccess,
            login,
            updateRoleSession,
            logout,
          }}
        >
        {children}
      </AuthContext.Provider>
    );
};

export const useAuth = () =>useContext(AuthContext);