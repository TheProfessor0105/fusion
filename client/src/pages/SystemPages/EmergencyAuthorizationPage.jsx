import React, { useEffect, useMemo, useState } from "react";
import {
  Box,
  Button,
  Group,
  Paper,
  Select,
  Table,
  Text,
  TextInput,
  Title,
} from "@mantine/core";
import { notifications } from "@mantine/notifications";
import axios from "axios";

const EmergencyAuthorizationPage = () => {
  const API_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";
  const [sessions, setSessions] = useState([]);
  const [summary, setSummary] = useState({});
  const [statusFilter, setStatusFilter] = useState("");
  const [loadingTable, setLoadingTable] = useState(false);
  const [meta, setMeta] = useState({
    approved_by: "Emergency Approver",
    authorization_code: "",
    approval_notes: "",
    revoked_by: "super_admin",
    revoke_reason: "manual_revoke",
  });

  const rows = useMemo(() => (Array.isArray(sessions) ? sessions : []), [sessions]);

  const fetchSessions = async () => {
    try {
      setLoadingTable(true);
      const params = {};
      if (statusFilter) params.status = statusFilter;
      const response = await axios.get(`${API_URL}/api/emergency-access/`, { params });
      setSessions(Array.isArray(response.data?.sessions) ? response.data.sessions : []);
      setSummary(response.data?.summary || {});
    } catch (_error) {
      setSessions([]);
      setSummary({});
      notifications.show({ title: "Error", message: "Could not load emergency sessions", color: "red" });
    } finally {
      setLoadingTable(false);
    }
  };

  useEffect(() => {
    fetchSessions();
    const timer = window.setInterval(fetchSessions, 15000);
    return () => window.clearInterval(timer);
  }, [statusFilter]);

  const authorize = async (id) => {
    if (!meta.authorization_code.trim()) {
      notifications.show({ title: "Error", message: "Authorization code is required", color: "red" });
      return;
    }
    try {
      const response = await axios.post(`${API_URL}/api/emergency-access/approve/`, {
        id,
        approved_by: meta.approved_by,
        authorization_code: meta.authorization_code,
        approval_notes: meta.approval_notes,
      });
      notifications.show({
        title: "Authorized",
        message: `${response.data?.message || "Emergency access granted"} (${response.data?.message_id || "EMERGENCY-ACCESS-GRANTED"})`,
        color: "green",
      });
      fetchSessions();
    } catch (error) {
      const message = error?.response?.data?.error || "Authorization failed";
      notifications.show({ title: "Error", message, color: "red" });
    }
  };

  const revoke = async (id) => {
    try {
      const response = await axios.post(`${API_URL}/api/emergency-access/revoke/`, {
        id,
        revoked_by: meta.revoked_by,
        reason: meta.revoke_reason,
      });
      notifications.show({
        title: "Revoked",
        message: `${response.data?.message || "Emergency access revoked"} (${response.data?.message_id || "EMERGENCY-ACCESS-REVOKED"})`,
        color: "yellow",
      });
      fetchSessions();
    } catch (error) {
      const message = error?.response?.data?.error || "Revoke failed";
      notifications.show({ title: "Error", message, color: "red" });
    }
  };

  return (
    <Box p="md" style={{ minHeight: "100vh", background: "#f7f8fa" }}>
      <Title order={2} mb="md">Request Authorization Control</Title>

      <Paper withBorder p="md" mb="md">
        <Text size="sm" c="dimmed" mb="sm">Authorize pending emergency requests, monitor temporary sessions, and revoke access if needed.</Text>
        <Group align="end">
          <TextInput
            label="Approved By"
            value={meta.approved_by}
            onChange={(event) => setMeta((prev) => ({ ...prev, approved_by: event.currentTarget.value }))}
            w={180}
          />
          <TextInput
            label="Authorization Code"
            value={meta.authorization_code}
            onChange={(event) => setMeta((prev) => ({ ...prev, authorization_code: event.currentTarget.value }))}
            w={180}
          />
          <TextInput
            label="Approval Notes"
            value={meta.approval_notes}
            onChange={(event) => setMeta((prev) => ({ ...prev, approval_notes: event.currentTarget.value }))}
            w={220}
          />
          <TextInput
            label="Revoked By"
            value={meta.revoked_by}
            onChange={(event) => setMeta((prev) => ({ ...prev, revoked_by: event.currentTarget.value }))}
            w={160}
          />
          <TextInput
            label="Revoke Reason"
            value={meta.revoke_reason}
            onChange={(event) => setMeta((prev) => ({ ...prev, revoke_reason: event.currentTarget.value }))}
            w={180}
          />
        </Group>
      </Paper>

      <Paper withBorder p="md">
        <Group justify="space-between" mb="sm">
          <Title order={4}>Emergency Sessions</Title>
          <Group>
            <Select
              placeholder="Filter status"
              value={statusFilter}
              onChange={(value) => setStatusFilter(value || "")}
              clearable
              data={[
                { value: "pending_authorization", label: "Pending Authorization" },
                { value: "active", label: "Active" },
                { value: "expired", label: "Expired" },
                { value: "revoked", label: "Revoked" },
              ]}
              w={220}
            />
            <Button variant="light" onClick={fetchSessions} loading={loadingTable}>Refresh</Button>
          </Group>
        </Group>

        <Text size="sm" mb="xs">
          Summary: total {summary.total || 0}, active {summary.active || 0}, pending {summary.pending_authorization || 0}, expired {summary.expired || 0}, revoked {summary.revoked || 0}
        </Text>

        <Table striped withTableBorder>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>ID</Table.Th>
              <Table.Th>User</Table.Th>
              <Table.Th>Requested Role</Table.Th>
              <Table.Th>Status</Table.Th>
              <Table.Th>Expires</Table.Th>
              <Table.Th>Remaining(s)</Table.Th>
              <Table.Th>Usage Count</Table.Th>
              <Table.Th>Enhanced Logging</Table.Th>
              <Table.Th>Actions</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {rows.map((session) => {
              const status = String(session.status || "").toLowerCase();
              const canAuthorize = status === "pending_authorization" || status === "pending";
              const canRevoke = status === "active" || status === "pending_authorization" || status === "pending";
              return (
                <Table.Tr key={session.id}>
                  <Table.Td>{session.id}</Table.Td>
                  <Table.Td>{session.username}</Table.Td>
                  <Table.Td>{session.requested_role}</Table.Td>
                  <Table.Td>{session.status}</Table.Td>
                  <Table.Td>{session.monitoring?.expires_at || "-"}</Table.Td>
                  <Table.Td>{session.monitoring?.remaining_seconds ?? "-"}</Table.Td>
                  <Table.Td>{session.monitoring?.usage_count ?? 0}</Table.Td>
                  <Table.Td>{session.enhanced_logging ? "ON" : "OFF"}</Table.Td>
                  <Table.Td>
                    <Group gap="xs">
                      <Button size="xs" onClick={() => authorize(session.id)} disabled={!canAuthorize}>Authorize</Button>
                      <Button size="xs" color="red" variant="light" onClick={() => revoke(session.id)} disabled={!canRevoke}>Revoke</Button>
                    </Group>
                  </Table.Td>
                </Table.Tr>
              );
            })}
          </Table.Tbody>
        </Table>
      </Paper>
    </Box>
  );
};

export default EmergencyAuthorizationPage;