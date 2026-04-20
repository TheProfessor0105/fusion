import React, { useState } from "react";
import {
  Box,
  Button,
  Checkbox,
  Group,
  NumberInput,
  Paper,
  Select,
  TextInput,
  Title,
  Text,
} from "@mantine/core";
import { notifications } from "@mantine/notifications";
import axios from "axios";

const EmergencyRequestPage = () => {
  const API_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    username: "",
    requested_role: "",
    reason: "",
    emergency_type: "system_failure",
    severity: "critical",
    incident_ref: "",
    requested_by: "super_admin",
    ttl_minutes: 60,
    procedures_activated: false,
    authorization_available: false,
  });

  const handleSubmit = async () => {
    const username = String(form.username || "").trim();
    const requestedRole = String(form.requested_role || "").trim().toLowerCase();
    const reason = String(form.reason || "").trim();

    if (!username || !requestedRole || !reason) {
      notifications.show({ title: "Error", message: "Username, requested role, and reason are required", color: "red" });
      return;
    }

    try {
      setLoading(true);
      const response = await axios.post(`${API_URL}/api/emergency-access/request/`, {
        ...form,
        username,
        requested_role: requestedRole,
      });

      notifications.show({
        title: "Requested",
        message: `${response.data?.message || "Emergency request recorded"} (${response.data?.message_id || "EMERGENCY-REQUEST-RECORDED"})`,
        color: "green",
      });
    } catch (error) {
      const message = error?.response?.data?.error || "Emergency request failed";
      notifications.show({ title: "Error", message, color: "red" });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box p="md" style={{ minHeight: "100vh", background: "#f7f8fa" }}>
      <Title order={2} mb="md">Emergency Request Access</Title>

      <Paper withBorder p="md" mb="md">
        <Text size="sm" c="dimmed" mb="md">
          Use this screen to submit a new emergency access request. Authorization is handled separately.
        </Text>

        <Group align="end" mb="sm">
          <TextInput
            label="Username"
            value={form.username}
            onChange={(event) => setForm((prev) => ({ ...prev, username: event.currentTarget.value }))}
            w={180}
          />
          <TextInput
            label="Requested role"
            value={form.requested_role}
            onChange={(event) => setForm((prev) => ({ ...prev, requested_role: event.currentTarget.value }))}
            w={180}
          />
          <TextInput
            label="Reason"
            value={form.reason}
            onChange={(event) => setForm((prev) => ({ ...prev, reason: event.currentTarget.value }))}
            w={260}
          />
          <NumberInput
            label="TTL (min)"
            value={form.ttl_minutes}
            onChange={(value) => setForm((prev) => ({ ...prev, ttl_minutes: Number(value) || 60 }))}
            min={5}
            max={720}
            w={130}
          />
        </Group>

        <Group align="end" mb="sm">
          <Select
            label="Emergency Type"
            value={form.emergency_type}
            onChange={(value) => setForm((prev) => ({ ...prev, emergency_type: value || "system_failure" }))}
            data={[
              { value: "system_failure", label: "System Failure" },
              { value: "critical_incident", label: "Critical Incident" },
              { value: "security_event", label: "Security Event" },
            ]}
            w={180}
          />
          <Select
            label="Severity"
            value={form.severity}
            onChange={(value) => setForm((prev) => ({ ...prev, severity: value || "critical" }))}
            data={[
              { value: "high", label: "High" },
              { value: "critical", label: "Critical" },
              { value: "urgent", label: "Urgent" },
            ]}
            w={150}
          />
          <TextInput
            label="Incident Reference"
            value={form.incident_ref}
            onChange={(event) => setForm((prev) => ({ ...prev, incident_ref: event.currentTarget.value }))}
            w={220}
          />
          <TextInput
            label="Requested By"
            value={form.requested_by}
            onChange={(event) => setForm((prev) => ({ ...prev, requested_by: event.currentTarget.value }))}
            w={180}
          />
        </Group>

        <Group mb="md">
          <Checkbox
            label="Emergency procedures activated"
            checked={form.procedures_activated}
            onChange={(event) => setForm((prev) => ({ ...prev, procedures_activated: event.currentTarget.checked }))}
          />
          <Checkbox
            label="Authorization available"
            checked={form.authorization_available}
            onChange={(event) => setForm((prev) => ({ ...prev, authorization_available: event.currentTarget.checked }))}
          />
        </Group>

        <Button onClick={handleSubmit} loading={loading}>Submit Request</Button>
      </Paper>
    </Box>
  );
};

export default EmergencyRequestPage;
