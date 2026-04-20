import axiosInstance from "../context/axiosInstance";

const fallbackDepartments = [
  { id: 26, name: "Finance and Accounts" },
  { id: 27, name: "Establishment" },
  { id: 28, name: "Academics" },
  { id: 29, name: "Computer Science and Engineering" },
  { id: 30, name: "Electrical Engineering" },
  { id: 31, name: "Mechanical Engineering" },
  { id: 32, name: "Smart Manufacturing" },
];

const fallbackBatches = [
  { id: 13, year: 2016 },
  { id: 21, year: 2017 },
  { id: 34, year: 2018 },
  { id: 47, year: 2019 },
  { id: 58, year: 2020 },
  { id: 69, year: 2021 },
  { id: 81, year: 2022 },
  { id: 93, year: 2023 },
  { id: 104, year: 2024 },
];

const fallbackDesignationsByCategory = {
  faculty: [
    { id: 8, name: "faculty", full_name: "Faculty", type: "academic", basic: true, category: "faculty" },
    { id: 10, name: "deans", full_name: "Dean", type: "academic", basic: true, category: "faculty" },
    { id: 11, name: "director", full_name: "Director", type: "academic", basic: true, category: "faculty" },
    { id: 12, name: "hods", full_name: "Head of Department", type: "academic", basic: true, category: "faculty" },
  ],
  staff: [
    { id: 9, name: "staffs", full_name: "Staff", type: "administrative", basic: true, category: "staff" },
  ],
  student: [
    { id: 7, name: "student", full_name: "Student", type: "academic", basic: true, category: "student" },
  ],
};

const getFallbackDesignations = (designationType = {}) => {
  const { category = "student", basic = true } = designationType || {};
  return (fallbackDesignationsByCategory[category] || fallbackDesignationsByCategory.student).filter(
    (designation) => designation.basic === basic,
  );
};

export const createCustomRole = async (roleData) => {
  try {
    const response = await axiosInstance.post("/create-role/", roleData);
    return response.data;
  } catch (error) {
    console.error(
      "Error creating custom role:",
      error.response?.data || error.message,
    );
    throw error;
  }
};

export const getAllRoles = async () => {
  try {
    const response = await axiosInstance.get("/view-roles/");
    return response.data;
  } catch (error) {
    console.warn(
      "Falling back to local roles because the backend request failed:",
      error.response?.data || error.message,
    );
    return [
      ...fallbackDesignationsByCategory.student,
      ...fallbackDesignationsByCategory.faculty,
      ...fallbackDesignationsByCategory.staff,
    ];
  }
};

export const getAllDesignations = async (designationType) => {
  try {
    const response = await axiosInstance.post(
      "/view-designations/",
      designationType,
    );
    return response.data;
  } catch (error) {
    console.warn(
      "Falling back to local designations because the backend request failed:",
      error.response?.data || error.message,
    );
    return getFallbackDesignations(designationType);
  }
};

export const getAllDepartments = async () => {
  try {
    const response = await axiosInstance.get("/departments/");
    return response.data;
  } catch (error) {
    console.warn(
      "Falling back to local departments because the backend request failed:",
      error.response?.data || error.message,
    );
    return fallbackDepartments;
  }
};

export const getAllBatches = async () => {
  try {
    const response = await axiosInstance.get("/batches/");
    return response.data;
  } catch (error) {
    console.warn(
      "Falling back to local batches because the backend request failed:",
      error.response?.data || error.message,
    );
    return fallbackBatches;
  }
};
