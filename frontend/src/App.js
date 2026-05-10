import React, { useState } from "react";
import axios from "axios";

// -----------------------------
// Simple UI Components
// -----------------------------
const Card = ({ children }) => (
  <div style={{
    border: "1px solid #ddd",
    borderRadius: "10px",
    padding: "15px",
    marginBottom: "20px",
    boxShadow: "0 2px 5px rgba(0,0,0,0.1)"
  }}>
    {children}
  </div>
);

const Button = ({ children, ...props }) => (
  <button
    style={{
      padding: "10px",
      marginTop: "10px",
      background: "#007bff",
      color: "white",
      border: "none",
      borderRadius: "5px",
      cursor: "pointer"
    }}
    {...props}
  >
    {children}
  </button>
);

const API = "http://localhost:8000";

export default function App() {

  const [file, setFile] = useState(null);
  const [jobDesc, setJobDesc] = useState("");
  const [result, setResult] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [chat, setChat] = useState("");
  const [chatResponse, setChatResponse] = useState("");

  const [resumeText, setResumeText] = useState("");
  const [questions, setQuestions] = useState("");

  const [builtResume, setBuiltResume] = useState("");

  const [bulkFiles, setBulkFiles] = useState([]);
  const [ranking, setRanking] = useState([]);

  // -----------------------------
  // Common Axios Config
  // -----------------------------
  const axiosConfig = {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  };

  // -----------------------------
  // Resume Analyze
  // -----------------------------
  const handleAnalyze = async () => {
    if (!file) return alert("Upload resume first");

    try {
      setLoading(true);
      setError("");

      const formData = new FormData();
      formData.append("file", file);
      formData.append("job_desc", jobDesc);

      const res = await axios.post(`${API}/analyze`, formData, axiosConfig);

      setResult(res.data);
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Server error");
    } finally {
      setLoading(false);
    }
  };

  // -----------------------------
  // Bulk Analyze
  // -----------------------------
  const handleBulk = async () => {
    try {
      setLoading(true);

      const formData = new FormData();
      for (let i = 0; i < bulkFiles.length; i++) {
        formData.append("files", bulkFiles[i]);
      }
      formData.append("job_desc", jobDesc);

      const res = await axios.post(`${API}/bulk-analyze`, formData, axiosConfig);
      setRanking(res.data.ranking);

    } catch (err) {
      setError("Bulk analyze failed");
    } finally {
      setLoading(false);
    }
  };

  // -----------------------------
  // Chatbot
  // -----------------------------
  const handleChat = async () => {
    try {
      setLoading(true);

      const formData = new FormData();
      formData.append("query", chat);

      const res = await axios.post(`${API}/chatbot`, formData, axiosConfig);
      setChatResponse(res.data.response);

    } catch (err) {
      setError("Chatbot error");
    } finally {
      setLoading(false);
    }
  };

  // -----------------------------
  // Interview Questions
  // -----------------------------
  const handleQuestions = async () => {
    try {
      setLoading(true);

      const formData = new FormData();
      formData.append("resume_text", resumeText);
      formData.append("job_desc", jobDesc);

      const res = await axios.post(`${API}/interview-questions`, formData, axiosConfig);
      setQuestions(res.data.questions);

    } catch (err) {
      setError("Question generation failed");
    } finally {
      setLoading(false);
    }
  };

  // -----------------------------
  // Resume Builder
  // -----------------------------
  const handleBuildResume = async () => {
    try {
      setLoading(true);

      const formData = new FormData();
      formData.append("user_info", resumeText);
      formData.append("job_desc", jobDesc);

      const res = await axios.post(`${API}/build-resume`, formData, axiosConfig);
      setBuiltResume(res.data.resume);

    } catch (err) {
      setError("Resume build failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: "20px", fontFamily: "Arial" }}>

      <h1>🚀 AI Insights</h1>

      {loading && <p>⏳ Processing...</p>}
      {error && <p style={{ color: "red" }}>❌ {error}</p>}

      {/* Resume Analyzer */}
      <Card>
        <h2>📄 Resume Analyzer</h2>

        <input type="file" onChange={(e) => setFile(e.target.files[0])} />

        <textarea
          placeholder="Job Description"
          style={{ width: "100%", marginTop: "10px" }}
          onChange={(e) => setJobDesc(e.target.value)}
        />

        <Button onClick={handleAnalyze}>Analyze Resume</Button>

        {result && (
          <pre>{JSON.stringify(result, null, 2)}</pre>
        )}
      </Card>

      {/* Bulk Upload */}
      <Card>
        <h2>📂 Bulk Resume Upload</h2>

        <input type="file" multiple onChange={(e) => setBulkFiles(e.target.files)} />

        <Button onClick={handleBulk}>Analyze All</Button>

        {ranking.map((r, i) => (
          <p key={i}>{r.filename} - {r.score}</p>
        ))}
      </Card>

      {/* Chatbot */}
      <Card>
        <h2>🤖 AI Chatbot</h2>

        <input
          type="text"
          placeholder="Ask..."
          style={{ width: "100%" }}
          onChange={(e) => setChat(e.target.value)}
        />

        <Button onClick={handleChat}>Ask</Button>

        <p>{chatResponse}</p>
      </Card>

      {/* Interview Questions */}
      <Card>
        <h2>❓ Interview Questions</h2>

        <textarea
          placeholder="Paste Resume Text"
          style={{ width: "100%" }}
          onChange={(e) => setResumeText(e.target.value)}
        />

        <Button onClick={handleQuestions}>Generate</Button>

        <pre>{questions}</pre>
      </Card>

      {/* Resume Builder */}
      <Card>
        <h2>📄 Resume Builder</h2>

        <textarea
          placeholder="Enter details"
          style={{ width: "100%" }}
          onChange={(e) => setResumeText(e.target.value)}
        />

        <Button onClick={handleBuildResume}>Build</Button>

        <pre>{builtResume}</pre>
      </Card>

    </div>
  );
}