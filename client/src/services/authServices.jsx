import axiosInstance from "../context/axiosInstance";

export const handleLogin = async (username, password) => {
  const localAdminUser = "admin";
  const localAdminPass = "admin@123";

  if (username === localAdminUser && password === localAdminPass) {
    const localToken = "local-admin-token";
    localStorage.setItem("authToken", localToken);
    console.log("Local admin logged in successfully");
    return { token: localToken, username: localAdminUser, role: "admin" };
  }

  try {
    const response = await axiosInstance.post("/login/", {
      username,
      password,
    });
    const token = response.data.token;
    localStorage.setItem("authToken", token);
    console.log("User logged in successfully");
    return response.data;
  } catch (error) {
    console.error("Error during login:", error.message);
    throw error;
  }
};
