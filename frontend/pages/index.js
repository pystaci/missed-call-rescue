import { useState, useEffect } from 'react';
import Link from 'next/link';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4001';
const STATUSES = ['', 'new', 'contacted', 'replied', 'converted', 'opted_out'];

export default function Inbox() {
  const [leads, setLeads] = useState([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);

  useEffect(() => {
    const params = new URLSearchParams({ page, per_page: 50 });
    if (status) params.set('status', status);
    fetch(`${API}/api/leads?${params}`)
      .then(r => r.json())
      .then(data => { setLeads(data.leads || []); setTotal(data.total || 0); })
      .catch(() => {});
  }, [status, page]);

  return (
    <div className="container">
      <div className="header">
        <h1>Missed-Call Rescue Inbox</h1>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <a href={`${API}/api/leads/export/csv`} className="btn btn-outline">Export CSV</a>
          <button className="btn btn-primary" onClick={() => {
            fetch(`${API}/api/test/missed-call`, { method: 'POST' })
              .then(r => r.json())
              .then(() => { setPage(1); setStatus(''); setTimeout(() => window.location.reload(), 500); });
          }}>Test Missed Call</button>
          {process.env.NEXT_PUBLIC_STRIPE_PAYMENT_LINK_URL && (
            <a href={process.env.NEXT_PUBLIC_STRIPE_PAYMENT_LINK_URL} target="_blank" rel="noopener noreferrer" className="btn btn-success">Subscribe ($99/mo)</a>
          )}
        </div>
      </div>

      <div className="filters" style={{ marginBottom: '1rem' }}>
        {STATUSES.map(s => (
          <button key={s} className={`btn ${status === s ? 'btn-primary' : 'btn-outline'}`}
            onClick={() => { setStatus(s); setPage(1); }}>
            {s || 'All'}
          </button>
        ))}
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <table>
          <thead>
            <tr><th>Phone</th><th>Status</th><th>Details</th><th>Follow-ups</th><th>Created</th></tr>
          </thead>
          <tbody>
            {leads.length === 0 && (
              <tr><td colSpan={5} style={{ textAlign: 'center', padding: '2rem', color: '#6b7280' }}>
                No leads yet. Click "Test Missed Call" to simulate one.
              </td></tr>
            )}
            {leads.map(l => (
              <tr key={l.id}>
                <td><Link href={`/leads/${l.id}`}>{l.phone}</Link></td>
                <td><span className={`badge badge-${l.status}`}>{l.status}</span></td>
                <td style={{ maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {l.details || '—'}
                </td>
                <td>{l.followup_count}/2</td>
                <td>{new Date(l.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {total > 50 && (
        <div style={{ display: 'flex', gap: '0.5rem', marginTop: '1rem', justifyContent: 'center' }}>
          <button className="btn btn-outline" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>Prev</button>
          <span style={{ padding: '0.5rem' }}>Page {page}</span>
          <button className="btn btn-outline" disabled={leads.length < 50} onClick={() => setPage(p => p + 1)}>Next</button>
        </div>
      )}
    </div>
  );
}
