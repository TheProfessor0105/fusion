import React, { useEffect, useState } from "react";
import { Box, Button, Group, NumberInput, Table, TextInput, Title } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import axios from "axios";

const EmergencyAccessPage = () => {
  const API_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";
  const [sessions, setSessions] = useState([]);
  const [form, setForm] = useState({ username: "", requested_role: "", reason: "", ttl_minutes: 60 });

  const fetchSessions = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/emergency-access/`);
      setSessions(Array.isArray(response.data) ? response.data : []);
    } catch (_error) {
      notifications.show({ title: "Error", message: "Could not load sessions", color: "red" });
    }
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  const handleRequest = async () => {
    try {
      await axios.post(`${API_URL}/api/emergency-access/request/`, form);
      notifications.show({ title: "Requested", message: "Emergency request created", color: "green" });
      fetchSessions();
    } catch (_error) {
      notifications.show({ title: "Error", message: "Request failed", color: "red" });
    }
  };

  const approve = async (id) => {
    try {
      await axios.post(`${API_URL}/api/emergency-access/approve/`, { id });
      fetchSessions();
    } catch (_error) {
      notifications.show({ title: "Error", message: "Approve failed", color: "red" });
    }
  };

  const revoke = async (id) => {
    try {
      await axios.post(`${API_URL}/api/emergency-access/revoke/`, { id });
      fetchSessions();
    } catch (_error) {
      notifications.show({ title: "Error", message: "Revoke failed", color: "red" });
    }
  };

  return (
    <Box p="md" style={{ minHeight: "100vh", background: "#f7f8fa" }}>
      <Title order={2} mb="md">Emergency Access</Title>

      <Group align="end" mb="lg">
        <TextInput label="Username" value={form.username} onChange={(event) => setForm((prev) => ({ ...prev, username: event.currentTarget.value }))} />
        <TextInput label="Requested role" value={form.requested_role} onChange={(event) => setForm((prev) => ({ ...prev, requested_role: event.currentTarget.value }))} />
        <TextInput label="Reason" value={form.reason} onChange={(event) => setForm((prev) => ({ ...prev, reason: event.currentTarget.value }))} />
        <NumberInput label="TTL (min)" value={form.ttl_minutes} onChange={(value) => setForm((prev) => ({ ...prev, ttl_minutes: Number(value) || 60 }))} min={1} max={1440} />
        <Button onClick={handleRequest}>Request</Button>
      </Group>

      <Table striped withTableBorder>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>ID</Table.Th>
            <Table.Th>Username</Table.Th>
            <Table.Th>Role</Table.Th>
            <Table.Th>Status</Table.Th>
            <Table.Th>Expires</Table.Th>
            <Table.Th>Actions</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {sessions.map((session) => (
            <Table.Tr key={session.id}>
              <Table.Td>{session.id}</Table.Td>
              <Table.Td>{session.username}</Table.Td>
              <Table.Td>{session.requested_role}</Table.Td>
              <Table.Td>{session.status}</Table.Td>
              <Table.Td>{session.expires_at}</Table.Td>
              <Table.Td>
                <Group gap="xs">
                  <Button size="xs" onClick={() => approve(session.id)}>Approve</Button>
                  <Button size="xs" color="red" variant="light" onClick={() => revoke(session.id)}>Revoke</Button>
                </Group>
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Box>
  );
};

export default EmergencyAccessPage;
