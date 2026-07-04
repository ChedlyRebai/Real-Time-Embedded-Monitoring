import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import './App.css';

const API_BASE_URL = 'http://localhost:8000';

function App() {
  const [latestMetrics, setLatestMetrics] = useState(null);
  const [historyData, setHistoryData] = useState([]);
  const [devices, setDevices] = useState([]);
  const [selectedDevice, setSelectedDevice] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [timeRange, setTimeRange] = useState(1);

  useEffect(() => {
    fetchDevices();
  }, []);

  useEffect(() => {
    if (selectedDevice) {
      fetchHistory(selectedDevice, timeRange);
      fetchLatest();
    }
  }, [selectedDevice, timeRange]);

  const fetchDevices = async () => {
    try {
      console.log('Fetching devices...');
      const response = await axios.get(`${API_BASE_URL}/metrics/devices`, {
        timeout: 5000
      });
      console.log('Devices response:', response.data);
      
      const deviceList = response.data.devices || [];
      setDevices(deviceList);
      
      if (deviceList.length > 0) {
        setSelectedDevice(deviceList[0]);
      } else {
        setError('No devices found. Make sure your Rust agent is sending data.');
        setLoading(false);
      }
    } catch (err) {
      console.error('Error fetching devices:', err);
      setError(`Failed to fetch devices: ${err.message}`);
      setLoading(false);
    }
  };

  const fetchLatest = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/metrics/latest`, {
        timeout: 5000
      });
      setLatestMetrics(response.data);
    } catch (err) {
      console.error('Error fetching latest metrics:', err);
    }
  };

  const fetchHistory = async (device, hours) => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE_URL}/metrics/history`, {
        params: { device, hours },
        timeout: 5000
      });
      setHistoryData(response.data.data || []);
      setError(null);
    } catch (err) {
      console.error('Error fetching history:', err);
      setError(`Failed to fetch history: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const formatTime = (timestamp) => {
    if (!timestamp) return '';
    try {
      const date = new Date(timestamp);
      return date.toLocaleTimeString();
    } catch {
      return '';
    }
  };

  const getLatestValue = (field) => {
    if (!latestMetrics) return '--';
    const value = latestMetrics[field];
    return value !== null && value !== undefined ? value.toFixed(1) : '--';
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>📊 System Metrics Dashboard</h1>
        <p>Real-time monitoring for IoT devices</p>
      </header>

      <div className="container">
        <div className="controls">
          <div className="control-group">
            <label>Device:</label>
            <select 
              value={selectedDevice} 
              onChange={(e) => setSelectedDevice(e.target.value)}
              className="select"
            >
              {devices.length === 0 ? (
                <option value="">No devices available</option>
              ) : (
                devices.map(device => (
                  <option key={device} value={device}>{device}</option>
                ))
              )}
            </select>
          </div>

          <div className="control-group">
            <label>Time Range:</label>
            <select 
              value={timeRange} 
              onChange={(e) => setTimeRange(Number(e.target.value))}
              className="select"
            >
              <option value={0.5}>30 minutes</option>
              <option value={1}>1 hour</option>
              <option value={3}>3 hours</option>
              <option value={6}>6 hours</option>
              <option value={12}>12 hours</option>
              <option value={24}>24 hours</option>
            </select>
          </div>

          <button onClick={() => fetchHistory(selectedDevice, timeRange)} className="btn-refresh">
            🔄 Refresh
          </button>
        </div>

        <div className="metrics-cards">
          <div className="metric-card">
            <h3>CPU Usage</h3>
            <div className="metric-value">{getLatestValue('cpu')}%</div>
            <div className="metric-sub">Current</div>
          </div>
          <div className="metric-card">
            <h3>RAM Usage</h3>
            <div className="metric-value">{getLatestValue('ram')}%</div>
            <div className="metric-sub">Current</div>
          </div>
          <div className="metric-card">
            <h3>Device</h3>
            <div className="metric-value" style={{ fontSize: '1.2rem' }}>
              {latestMetrics?.device || '--'}
            </div>
            <div className="metric-sub">Active</div>
          </div>
        </div>

        <div className="charts">
          {error ? (
            <div className="error">{error}</div>
          ) : loading ? (
            <div className="loading">Loading data...</div>
          ) : historyData.length > 0 ? (
            <>
              <div className="chart-container">
                <h2>CPU Usage Over Time</h2>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={historyData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis 
                      dataKey="time" 
                      tickFormatter={formatTime}
                      interval={Math.floor(historyData.length / 10)}
                    />
                    <YAxis domain={[0, 100]} />
                    <Tooltip 
                      labelFormatter={(label) => new Date(label).toLocaleString()}
                      formatter={(value) => `${Number(value).toFixed(1)}%`}
                    />
                    <Legend />
                    <Line 
                      type="monotone" 
                      dataKey="cpu" 
                      stroke="#8884d8" 
                      strokeWidth={2}
                      dot={false}
                      name="CPU Usage"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <div className="chart-container">
                <h2>RAM Usage Over Time</h2>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={historyData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis 
                      dataKey="time" 
                      tickFormatter={formatTime}
                      interval={Math.floor(historyData.length / 10)}
                    />
                    <YAxis domain={[0, 100]} />
                    <Tooltip 
                      labelFormatter={(label) => new Date(label).toLocaleString()}
                      formatter={(value) => `${Number(value).toFixed(1)}%`}
                    />
                    <Legend />
                    <Line 
                      type="monotone" 
                      dataKey="ram" 
                      stroke="#82ca9d" 
                      strokeWidth={2}
                      dot={false}
                      name="RAM Usage"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </>
          ) : (
            <div className="no-data">
              <p>No data available</p>
              <p style={{ fontSize: '0.9rem', color: '#999' }}>
                Make sure your Rust agent is running and sending data via MQTT
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
