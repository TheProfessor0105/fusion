import React, { useEffect, useMemo, useState } from "react";
import { Box, Button, Group, Select, Table, TextInput, Title } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import axios from "axios";

const AuditLogPage = () => {
  const API_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ action: "", actor: "", q: "" });

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const params = {};
      if (filters.action) params.action = filters.action;
      if (filters.actor.trim()) params.actor = filters.actor.trim();
      if (filters.q.trim()) params.q = filters.q.trim();
      const response = await axios.get(`${API_URL}/api/audit-logs/`, { params });
      setLogs(Array.isArray(response.data) ? response.data : []);
    } catch (_error) {
      notifications.show({ title: "Error", message: "Could not load audit logs", color: "red" });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  const actionOptions = useMemo(() => {
    const setValues = new Set(logs.map((log) => String(log.action || "")).filter(Boolean));
    return Array.from(setValues).map((value) => ({ value, label: value }));
  }, [logs]);

  const handleExport = () => {
    window.open(`${API_URL}/api/audit-logs/export/`, "_blank", "noopener,noreferrer");
  };

  return (
    <Box p="md" style={{ minHeight: "100vh", background: "#f7f8fa" }}>
      <Title order={2} mb="md">Audit Logs</Title>
      <Group mb="md" align="end">
        <Select
          label="Action"
          placeholder="All actions"
          clearable
          data={actionOptions}
          value={filters.action}
          onChange={(value) => setFilters((prev) => ({ ...prev, action: value || "" }))}
          w={220}
        />
        <TextInput
          label="Actor"
          placeholder="actor username"
          value={filters.actor}
          onChange={(event) => setFilters((prev) => ({ ...prev, actor: event.currentTarget.value }))}
          w={220}
        />
        <TextInput
          label="Search"
          placeholder="keyword"
          value={filters.q}
          onChange={(event) => setFilters((prev) => ({ ...prev, q: event.currentTarget.value }))}
          w={220}
        />
        <Button onClick={fetchLogs} loading={loading}>Apply</Button>
        <Button variant="light" onClick={handleExport}>Export CSV</Button>
      </Group>

      <Table striped highlightOnHover withTableBorder>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>ID</Table.Th>
            <Table.Th>Timestamp</Table.Th>
            <Table.Th>Action</Table.Th>
            <Table.Th>Actor</Table.Th>
            <Table.Th>Target</Table.Th>
            <Table.Th>Details</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {logs.map((log) => (
            <Table.Tr key={log.id}>
              <Table.Td>{log.id}</Table.Td>
              <Table.Td>{log.timestamp}</Table.Td>
              <Table.Td>{log.action}</Table.Td>
              <Table.Td>{log.actor}</Table.Td>
              <Table.Td>{log.target}</Table.Td>
              <Table.Td>{JSON.stringify(log.details || {})}</Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Box>
  );
};

export default AuditLogPage;
