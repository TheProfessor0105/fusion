import axiosInstance from "../context/axiosInstance";

const FALLBACK_STUDENTS = [
  { id: 1, username: "student001", full_name: "Rahul Kumar", user_type: "student", programme: "B.Tech", discipline: "Computer Science", batch: 13, curr_semester_no: 4, category: "OBC", gender: "M" },
  { id: 2, username: "student002", full_name: "Priya Singh", user_type: "student", programme: "B.Tech", discipline: "Mechanical Engineering", batch: 13, curr_semester_no: 3, category: "General", gender: "F" },
  { id: 3, username: "student003", full_name: "Arjun Patel", user_type: "student", programme: "B.Tech", discipline: "Electrical Engineering", batch: 13, curr_semester_no: 2, category: "SC", gender: "M" },
];

const FALLBACK_FACULTY = [
  { id: 1, username: "faculty001", full_name: "Dr. Rajesh Kumar", user_type: "faculty", department: "Computer Science and Engineering", designations: ["Professor", "Head of Department"], gender: "M" },
  { id: 2, username: "faculty002", full_name: "Dr. Meera Sharma", user_type: "faculty", department: "Mechanical Engineering", designations: ["Associate Professor"], gender: "F" },
  { id: 3, username: "faculty003", full_name: "Dr. Sunil Verma", user_type: "faculty", department: "Electrical Engineering", designations: ["Assistant Professor"], gender: "M" },
];

const FALLBACK_STAFF = [
  { id: 1, username: "staff001", full_name: "Ramesh Singh", user_type: "staff", gender: "M", designations: ["Dealing Assistant"] },
  { id: 2, username: "staff002", full_name: "Kavita Desai", user_type: "staff", gender: "F", designations: ["Support Staff"] },
  { id: 3, username: "staff003", full_name: "Anil Kumar", user_type: "staff", gender: "M", designations: ["Technical Staff"] },
];

export const createUser = async (userData) => {
  try {
    const response = await axiosInstance.post("/users/add/", userData);
    return response.data;
  } catch (error) {
    console.error(
      "Error creating user:",
      error.response?.data || error.message,
    );
    throw error;
  }
};

export const createStudent = async (userData) => {
  try {
    const response = await axiosInstance.post("/users/add-student/", userData);
    return response.data;
  } catch (error) {
    console.error(
      `Error creating student: ${error.response?.data || error.message}`,
    );
    throw error;
  }
};

export const createFaculty = async (userData) => {
  try {
    const response = await axiosInstance.post("/users/add-faculty/", userData);
    return response.data;
  } catch (error) {
    console.error(
      "Error creating faculty:",
      error.response?.data || error.message,
    );
    throw error;
  }
};

export const createStaff = async (userData) => {
  try {
    const response = await axiosInstance.post("/users/add-staff/", userData);
    return response.data;
  } catch (error) {
    console.error(
      "Error creating staff:",
      error.response?.data || error.message,
    );
    throw error;
  }
};

export const resetPassword = async (userData) => {
  try {
    const response = await axiosInstance.post(
      "/users/reset_password/",
      userData,
    );
    return response.data;
  } catch (error) {
    console.error(
      "Error resetting password:",
      error.response?.data || error.message,
    );
    throw error;
  }
};

export const bulkUploadUsers = async (userData) => {
  try {
    const response = await axiosInstance.post("/users/import/", userData);
    return response.data;
  } catch (error) {
    console.error(
      "Error uploading users:",
      error.response?.data || error.message,
    );
    throw error;
  }
};

export const downloadSampleCSV = async () => {
  try {
    const response = await axiosInstance.get("/download-sample-csv", {
      responseType: "blob",
    });

    const blob = new Blob([response.data], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sample.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (error) {
    console.error(
      "Error fetching sample CSV:",
      error.response?.data || error.message,
    );
    throw error;
  }
};

export const fetchUsersByType = async (type) => {
  try {
    const response = await axiosInstance.get("/users", {
      params: { type },
    });
    return response.data;
  } catch (error) {
    console.error(
      "Error fetching users:",
      error.response?.data || error.message,
    );
    // Return fallback data if API fails
    if (type === "student") {
      return FALLBACK_STUDENTS;
    } else if (type === "faculty") {
      return FALLBACK_FACULTY;
    } else if (type === "staff") {
      return FALLBACK_STAFF;
    }
    return [];
  }
};
