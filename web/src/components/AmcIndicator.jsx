import { useEffect, useState } from 'react';
import { amcApi } from '../api';

export default function AmcIndicator({ coverage, customer, location, branchId }) {
  const [result, setResult] = useState(null);
  const customerId = customer?.customer_id;
  useEffect(() => {
    let active = true;
    if (customerId) amcApi.list(customerId).then(({ data }) => {
      if (active) setResult({ customerId, contracts: data.contracts || data || [], error: false });
    }).catch(() => { if (active) setResult({ customerId, contracts: [], error: true }); });
    return () => { active = false; };
  }, [customerId]);
  const contracts = result && result.customerId === customerId ? result.contracts : [];
  const error = result && result.customerId === customerId && result.error;
  const normalize = value => (value || '').trim().replace(/\s+/g, ' ').toLowerCase();
  const contract = coverage || contracts.find(c => c.status === 'active' && (c.branch_id ? c.branch_id === branchId : normalize(c.location) === normalize(location)));
  if (error) return <p role="status">Unable to check AMC coverage.</p>;
  if (!contract) return null;
  return <div role="status" style={{ background: 'var(--color-accent-dim)', color: 'var(--color-accent)', border: '1px solid var(--color-border)', borderRadius: 6, padding: '10px 14px', margin: '8px 0', whiteSpace: 'normal' }}>
    <strong>AMC Customer</strong> | {contract.free_visits_used}/4 free visits used | <strong>{contract.free_visits_remaining} remaining</strong>
    {contract.free_visits_remaining === 0 && <span> | Extra visit charges apply</span>}
  </div>;
}
