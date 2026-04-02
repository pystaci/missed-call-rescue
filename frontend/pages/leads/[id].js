import { useRouter } from 'next/router';
import { useState, useEffect } from 'react';
import Link from 'next/link';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4001';

export default function LeadDetail() {
  const router = useRouter();
  const { id } = router.query;
  const [lead, setLead] = useState(null);
  const [messages, setMessages] = useState([]);

  useEffect(() => {
    if (!id) return;
    fetch(`${API}/api/leads/${id}`)
      .then(r => r.json())
      .then(data => { setLead(data.lead); setMessages(data.messages || []); })
      .catch(() => {});
  }, [id]);

  if (!lead) return <div className="container"><p>Loading...</p></div>;

  return (
    <div className="container">
      <Link href="/" style={{ fontSize: '0.875rem' }}>&larr; Back to inbox</Link>

      <div className="card" style={{ marginTop: '1rem' }}>
        <h1>{lead.phone}</h1>
        <div style={{ display: 'flex', gap: '1rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
          <span className={`badge badge-${lead.status}`}>{lead.status}</span>
          <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>
            Created: {new Date(lead.created_at).toLocaleString()}
          </span>
          {lead.replied_at && (
            <span style={{ color: '#6b7280', fontSize: '0.875rem' }}>
              Replied: {new Date(lead.replied_at).toLocaleString()}
            </span>
          )}
        </div>
        {lead.name && <p style={{ marginTop: '0.5rem' }}><strong>Name:</strong> {lead.name}</p>}
        {lead.address && <p><strong>Address:</strong> {lead.address}</p>}
        {lead.details && <p><strong>Details:</strong> {lead.details}</p>}
        <p style={{ marginTop: '0.5rem', color: '#6b7280', fontSize: '0.875rem' }}>
          Follow-ups: {lead.followup_count}/2 | Opted out: {lead.opted_out ? 'Yes' : 'No'} | Niche: {lead.niche}
        </p>
      </div>

      <h2 style={{ marginTop: '1.5rem', marginBottom: '0.75rem', fontSize: '1.1rem' }}>Message History</h2>
      <div className="card">
        {messages.length === 0 && <p style={{ color: '#6b7280' }}>No messages yet.</p>}
        {messages.map(m => (
          <div key={m.id} className={`msg ${m.direction === 'outbound' ? 'msg-out' : 'msg-in'}`}>
            <div>{m.message}</div>
            <div className="msg-meta">
              {m.direction === 'outbound' ? 'Sent' : 'Received'} &middot; {m.status} &middot; {new Date(m.created_at).toLocaleString()}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
