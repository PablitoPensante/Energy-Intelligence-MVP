import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  Database,
  Pencil,
  Plus,
  RefreshCw,
  Save,
  ShieldAlert,
  Trash2,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import "./styles.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const categories = ["clima", "seguridad", "economia", "regulacion"];
const risks = ["bajo", "medio", "alto", "critico"];
const colors = {
  clima: "#1d9bf0",
  seguridad: "#ef4444",
  economia: "#16a34a",
  regulacion: "#7c3aed",
  bajo: "#22c55e",
  medio: "#eab308",
  alto: "#f97316",
  critico: "#dc2626",
};

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || "Error de la API");
  }
  if (response.status === 204) return null;
  return response.json();
}

function emptySource() {
  return {
    name: "",
    category: "clima",
    url: "",
    strategy: "html",
    selector: "body",
    refresh_minutes: 60,
    active: true,
  };
}

function emptyRecord(sourceId = "") {
  return {
    source_id: sourceId,
    title: "",
    summary: "",
    value: "",
    risk_level: "medio",
    payload: {},
  };
}

function formatSummary(summary) {
  if (!summary?.trim().startsWith("{")) return summary;
  try {
    const parsed = JSON.parse(summary);
    return Object.entries(parsed)
      .map(([key, value]) => `${key.replaceAll("_", " ")}: ${value}`)
      .join("; ");
  } catch {
    return summary;
  }
}

function App() {
  const [sources, setSources] = useState([]);
  const [records, setRecords] = useState([]);
  const [summary, setSummary] = useState(null);
  const [sourceForm, setSourceForm] = useState(emptySource());
  const [recordForm, setRecordForm] = useState(emptyRecord());
  const [editingSourceId, setEditingSourceId] = useState(null);
  const [editingRecordId, setEditingRecordId] = useState(null);
  const [filters, setFilters] = useState({ category: "", risk: "" });
  const [status, setStatus] = useState("Listo");
  const [loading, setLoading] = useState(false);

  async function loadData() {
    const query = new URLSearchParams();
    if (filters.category) query.set("category", filters.category);
    if (filters.risk) query.set("risk_level", filters.risk);
    const suffix = query.toString() ? `?${query}` : "";
    const [sourceData, recordData, summaryData] = await Promise.all([
      request("/sources"),
      request(`/records${suffix}`),
      request("/dashboard/summary"),
    ]);
    setSources(sourceData);
    setRecords(recordData);
    setSummary(summaryData);
    if (!recordForm.source_id && sourceData[0]) {
      setRecordForm((current) => ({ ...current, source_id: sourceData[0].id }));
    }
  }

  useEffect(() => {
    loadData().catch((error) => setStatus(error.message));
  }, [filters.category, filters.risk]);

  const categoryChart = useMemo(
    () =>
      Object.entries(summary?.records_by_category || {}).map(([name, value]) => ({
        name,
        value,
      })),
    [summary]
  );
  const riskChart = useMemo(
    () =>
      Object.entries(summary?.records_by_risk || {}).map(([name, value]) => ({
        name,
        value,
      })),
    [summary]
  );

  async function handleSourceSubmit(event) {
    event.preventDefault();
    setLoading(true);
    try {
      const body = JSON.stringify(sourceForm);
      if (editingSourceId) {
        await request(`/sources/${editingSourceId}`, { method: "PATCH", body });
        setStatus("Fuente actualizada");
      } else {
        await request("/sources", { method: "POST", body });
        setStatus("Fuente creada");
      }
      setEditingSourceId(null);
      setSourceForm(emptySource());
      await loadData();
    } catch (error) {
      setStatus(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRecordSubmit(event) {
    event.preventDefault();
    setLoading(true);
    try {
      const payload = { ...recordForm, source_id: Number(recordForm.source_id) };
      const body = JSON.stringify(payload);
      if (editingRecordId) {
        await request(`/records/${editingRecordId}`, { method: "PATCH", body });
        setStatus("Registro actualizado");
      } else {
        await request("/records", { method: "POST", body });
        setStatus("Registro creado");
      }
      setEditingRecordId(null);
      setRecordForm(emptyRecord(sources[0]?.id || ""));
      await loadData();
    } catch (error) {
      setStatus(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function deleteItem(path, label) {
    setLoading(true);
    try {
      await request(path, { method: "DELETE" });
      setStatus(`${label} eliminado`);
      await loadData();
    } catch (error) {
      setStatus(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function runScrape(sourceId = "") {
    setLoading(true);
    try {
      await request(sourceId ? `/scrape/${sourceId}` : "/scrape", { method: "POST" });
      setStatus(sourceId ? "Extraccion ejecutada" : "Extraccion masiva ejecutada");
      await loadData();
    } catch (error) {
      setStatus(error.message);
    } finally {
      setLoading(false);
    }
  }

  function editSource(source) {
    setEditingSourceId(source.id);
    setSourceForm({
      name: source.name,
      category: source.category,
      url: source.url,
      strategy: source.strategy,
      selector: source.selector,
      refresh_minutes: source.refresh_minutes,
      active: source.active,
    });
  }

  function editRecord(record) {
    setEditingRecordId(record.id);
    setRecordForm({
      source_id: record.source_id,
      title: record.title,
      summary: record.summary,
      value: record.value || "",
      risk_level: record.risk_level,
      payload: record.payload || {},
    });
  }

  return (
    <main>
      <section className="topbar">
        <div>
          <h1>Energy Intelligence</h1>
          <p>Monitoreo publico de clima, seguridad, economia y regulacion para decisiones del sector electrico.</p>
        </div>
        <button className="primary" onClick={() => runScrape()} disabled={loading} title="Ejecutar scraping masivo">
          <RefreshCw size={18} />
          Scraping
        </button>
      </section>

      <section className="metrics">
        <Metric icon={<Database />} label="Fuentes" value={summary?.total_sources || 0} />
        <Metric icon={<Activity />} label="Activas" value={summary?.active_sources || 0} />
        <Metric icon={<ShieldAlert />} label="Registros" value={summary?.total_records || 0} />
        <div className="status">{status}</div>
      </section>

      <section className="analytics">
        <div className="panel">
          <h2>Registros por categoria</h2>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={categoryChart}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {categoryChart.map((entry) => (
                  <Cell key={entry.name} fill={colors[entry.name]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="panel">
          <h2>Nivel de riesgo</h2>
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie data={riskChart} dataKey="value" nameKey="name" outerRadius={88} label>
                {riskChart.map((entry) => (
                  <Cell key={entry.name} fill={colors[entry.name]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="workspace">
        <div className="panel">
          <h2>Fuentes de informacion</h2>
          <form onSubmit={handleSourceSubmit} className="form-grid">
            <input placeholder="Nombre" value={sourceForm.name} onChange={(e) => setSourceForm({ ...sourceForm, name: e.target.value })} required />
            <select value={sourceForm.category} onChange={(e) => setSourceForm({ ...sourceForm, category: e.target.value })}>
              {categories.map((item) => <option key={item}>{item}</option>)}
            </select>
            <input placeholder="URL publica" value={sourceForm.url} onChange={(e) => setSourceForm({ ...sourceForm, url: e.target.value })} required />
            <select value={sourceForm.strategy} onChange={(e) => setSourceForm({ ...sourceForm, strategy: e.target.value })}>
              <option value="html">html</option>
              <option value="json">json</option>
            </select>
            <input placeholder="Selector CSS o ruta JSON" value={sourceForm.selector} onChange={(e) => setSourceForm({ ...sourceForm, selector: e.target.value })} required />
            <input type="number" min="5" value={sourceForm.refresh_minutes} onChange={(e) => setSourceForm({ ...sourceForm, refresh_minutes: Number(e.target.value) })} />
            <label className="check">
              <input type="checkbox" checked={sourceForm.active} onChange={(e) => setSourceForm({ ...sourceForm, active: e.target.checked })} />
              Activa
            </label>
            <div className="actions">
              <button className="primary" disabled={loading} title="Guardar fuente">
                <Save size={17} />
                {editingSourceId ? "Actualizar" : "Crear"}
              </button>
              {editingSourceId && (
                <button type="button" onClick={() => { setEditingSourceId(null); setSourceForm(emptySource()); }} title="Cancelar edicion">
                  <X size={17} />
                </button>
              )}
            </div>
          </form>
          <div className="list">
            {sources.map((source) => (
              <article className="item" key={source.id}>
                <div>
                  <strong>{source.name}</strong>
                  <span>{source.category} · {source.strategy} · cada {source.refresh_minutes} min</span>
                </div>
                <div className="row-actions">
                  <button onClick={() => runScrape(source.id)} title="Extraer esta fuente"><RefreshCw size={16} /></button>
                  <button onClick={() => editSource(source)} title="Editar fuente"><Pencil size={16} /></button>
                  <button onClick={() => deleteItem(`/sources/${source.id}`, "Fuente")} title="Eliminar fuente"><Trash2 size={16} /></button>
                </div>
              </article>
            ))}
          </div>
        </div>

        <div className="panel">
          <h2>Registros recopilados</h2>
          <div className="filters">
            <select value={filters.category} onChange={(e) => setFilters({ ...filters, category: e.target.value })}>
              <option value="">Todas las categorias</option>
              {categories.map((item) => <option key={item}>{item}</option>)}
            </select>
            <select value={filters.risk} onChange={(e) => setFilters({ ...filters, risk: e.target.value })}>
              <option value="">Todos los riesgos</option>
              {risks.map((item) => <option key={item}>{item}</option>)}
            </select>
          </div>
          <form onSubmit={handleRecordSubmit} className="record-form">
            <select value={recordForm.source_id} onChange={(e) => setRecordForm({ ...recordForm, source_id: e.target.value })} required>
              {sources.map((source) => <option key={source.id} value={source.id}>{source.name}</option>)}
            </select>
            <input placeholder="Titulo" value={recordForm.title} onChange={(e) => setRecordForm({ ...recordForm, title: e.target.value })} required />
            <textarea placeholder="Resumen estrategico" value={recordForm.summary} onChange={(e) => setRecordForm({ ...recordForm, summary: e.target.value })} required />
            <input placeholder="Valor observado" value={recordForm.value} onChange={(e) => setRecordForm({ ...recordForm, value: e.target.value })} />
            <select value={recordForm.risk_level} onChange={(e) => setRecordForm({ ...recordForm, risk_level: e.target.value })}>
              {risks.map((item) => <option key={item}>{item}</option>)}
            </select>
            <div className="actions">
              <button className="primary" disabled={loading} title="Guardar registro">
                <Plus size={17} />
                {editingRecordId ? "Actualizar" : "Agregar"}
              </button>
              {editingRecordId && (
                <button type="button" onClick={() => { setEditingRecordId(null); setRecordForm(emptyRecord(sources[0]?.id || "")); }} title="Cancelar edicion">
                  <X size={17} />
                </button>
              )}
            </div>
          </form>
          <div className="records">
            {records.map((record) => (
              <article className="record" key={record.id}>
                <div>
                  <span className={`badge ${record.risk_level}`}>{record.risk_level}</span>
                  <strong>{record.title}</strong>
                  <p>{formatSummary(record.summary)}</p>
                  <small>{record.source?.name} · {new Date(record.collected_at).toLocaleString()}</small>
                </div>
                <div className="row-actions">
                  <button onClick={() => editRecord(record)} title="Editar registro"><Pencil size={16} /></button>
                  <button onClick={() => deleteItem(`/records/${record.id}`, "Registro")} title="Eliminar registro"><Trash2 size={16} /></button>
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}

function Metric({ icon, label, value }) {
  return (
    <div className="metric">
      {React.cloneElement(icon, { size: 20 })}
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
