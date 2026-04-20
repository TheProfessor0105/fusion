import React, { useState } from "react";
import { Box, Button, Checkbox, Group, MultiSelect, Select, TextInput, Title } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import axios from "axios";

const BulkOperationsPage = () => {
  const API_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";
  const [operation, setOperation] = useState("assign_role");
  const [usernamesText, setUsernamesText] = useState("");
  const [roles, setRoles] = useState([]);
  const [archiveType, setArchiveType] = useState("archived");
  const [previewOnly, setPreviewOnly] = useState(true);
  const [loading, setLoading] = useState(false);

  const usernames = usernamesText
    .split(/\r?\n|,/)
    .map((value) => value.trim())
    .filter(Boolean);

  const handleRun = async () => {
    if (!operation || usernames.length === 0) {
      notifications.show({ title: "Error", message: "Operation and usernames are required", color: "red" });
      return;
    }

    const payload = {};
    if (operation === "assign_role") payload.roles = roles;
    if (operation === "archive") payload.archive_type = archiveType;

    try {
      setLoading(true);
      const response = await axios.post(`${API_URL}/api/users/bulk-operations/`, {
        operation,
        usernames,
        preview_only: previewOnly,
        payload,
      });
      notifications.show({ title: "Success", message: JSON.stringify(response.data.summary || response.data), color: "green" });
    } catch (_error) {
      notifications.show({ title: "Error", message: "Bulk operation failed", color: "red" });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box p="md" style={{ minHeight: "100vh", background: "#f7f8fa" }}>
      <Title order={2} mb="md">Bulk Operations</Title>
      <Group align="end" mb="md">
        <Select
          label="Operation"
          value={operation}
          onChange={(value) => setOperation(value || "")}
          data={[
            { value: "assign_role", label: "Assign Role" },
            { value: "archive", label: "Archive" },
            { value: "deactivate", label: "Deactivate" },
          ]}
          w={200}
        />
        {operation === "assign_role" && (
          <MultiSelect
            label="Roles"
            data={roles.map((role) => ({ value: role, label: role }))}
            value={roles}
            onChange={setRoles}
            searchable
            creatable
            getCreateLabel={(query) => `+ Create ${query}`}
            onCreate={(query) => {
              const value = query.trim().toLowerCase();
              if (!value) return null;
              setRoles((prev) => (prev.includes(value) ? prev : [...prev, value]));
              return { value, label: value };
            }}
            w={260}
          />
        )}
        {operation === "archive" && (
          <TextInput
            label="Archive type"
            value={archiveType}
            onChange={(event) => setArchiveType(event.currentTarget.value)}
            w={220}
          />
        )}
      </Group>

      <TextInput
        label="Usernames (comma or newline separated)"
        placeholder="user1, user2"
        value={usernamesText}
        onChange={(event) => setUsernamesText(event.currentTarget.value)}
        mb="sm"
      />

      <Checkbox
        label="Preview only"
        checked={previewOnly}
        onChange={(event) => setPreviewOnly(event.currentTarget.checked)}
        mb="md"
      />

      <Button onClick={handleRun} loading={loading}>Run</Button>
    </Box>
  );
};

export default BulkOperationsPage;
