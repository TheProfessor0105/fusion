import React, { useEffect, useState } from "react";
import { Box, Button, Group, Textarea, Title } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import axios from "axios";

const DepartmentHierarchyPage = () => {
  const API_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";
  const [rawValue, setRawValue] = useState("{}");
  const [loading, setLoading] = useState(false);

  const fetchHierarchy = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_URL}/api/department-hierarchy/`);
      setRawValue(JSON.stringify(response.data || {}, null, 2));
    } catch (_error) {
      notifications.show({ title: "Error", message: "Could not load hierarchy", color: "red" });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHierarchy();
  }, []);

  const handleSave = async () => {
    try {
      const hierarchy = JSON.parse(rawValue || "{}");
      await axios.put(`${API_URL}/api/department-hierarchy/`, { hierarchy });
      notifications.show({ title: "Saved", message: "Hierarchy updated", color: "green" });
    } catch (_error) {
      notifications.show({ title: "Error", message: "Invalid JSON or request failed", color: "red" });
    }
  };

  return (
    <Box p="md" style={{ minHeight: "100vh", background: "#f7f8fa" }}>
      <Title order={2} mb="md">Department Hierarchy</Title>
      <Textarea
        label="Hierarchy JSON"
        description={"Example: {\"CSE\": {\"head\": \"alice\", \"staff\": [\"bob\"]}}"}
        minRows={18}
        value={rawValue}
        onChange={(event) => setRawValue(event.currentTarget.value)}
      />
      <Group mt="md">
        <Button onClick={handleSave}>Save</Button>
        <Button variant="light" onClick={fetchHierarchy} loading={loading}>Reload</Button>
      </Group>
    </Box>
  );
};

export default DepartmentHierarchyPage;
