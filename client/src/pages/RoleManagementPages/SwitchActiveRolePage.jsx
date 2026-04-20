import React, { useEffect, useState } from "react";
import { Box, Button, Group, Select, Text, TextInput, Title } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import axios from "axios";

const SwitchActiveRolePage = () => {
  const API_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";
  const [username, setUsername] = useState("");
  const [assignedRoles, setAssignedRoles] = useState([]);
  const [activeRole, setActiveRole] = useState("");

  const fetchRoles = async () => {
    const name = username.trim();
    if (!name) return;
    try {
      const response = await axios.get(`${API_URL}/api/roles/active/`, { params: { username: name } });
      const roles = Array.isArray(response.data.assigned_roles) ? response.data.assigned_roles : [];
      setAssignedRoles(roles);
      setActiveRole(response.data.active_role || "");
    } catch (_error) {
      notifications.show({ title: "Error", message: "Could not load roles", color: "red" });
    }
  };

  useEffect(() => {
    if (username.trim()) fetchRoles();
  }, []);

  const handleSwitch = async () => {
    try {
      await axios.post(`${API_URL}/api/roles/switch-active/`, { username: username.trim(), active_role: activeRole });
      notifications.show({ title: "Success", message: "Active role changed", color: "green" });
      fetchRoles();
    } catch (_error) {
      notifications.show({ title: "Error", message: "Role switch failed", color: "red" });
    }
  };

  return (
    <Box p="md" style={{ minHeight: "100vh", background: "#f7f8fa" }}>
      <Title order={2} mb="md">Switch Active Role</Title>
      <Group align="end" mb="md">
        <TextInput label="Username" value={username} onChange={(event) => setUsername(event.currentTarget.value)} w={260} />
        <Button variant="light" onClick={fetchRoles}>Fetch Roles</Button>
      </Group>

      <Select
        label="Assigned roles"
        placeholder="Select role"
        data={assignedRoles.map((role) => ({ value: role, label: role }))}
        value={activeRole}
        onChange={(value) => setActiveRole(value || "")}
        w={300}
      />

      <Text mt="sm">Current active role: {activeRole || "Not set"}</Text>
      <Button mt="md" onClick={handleSwitch} disabled={!username.trim() || !activeRole}>Switch Role</Button>
    </Box>
  );
};

export default SwitchActiveRolePage;
