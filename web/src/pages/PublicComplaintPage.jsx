import fieldNexaLogo from '../assets/fieldnexa-logo.png';
import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, BadgeCheck, CalendarClock, CircleCheck, ClipboardCheck, CloudUpload, LocateFixed, MapPin, NotebookPen, Phone, Search, UserRound, Wrench, X } from 'lucide-react';
import { publicApi } from '../api';
import { serviceProgress } from '../utils/serviceProgress';
import './PublicComplaintPage.css';
import DoorstepScene from './DoorstepScene';

const categories = ['Complaint / Repair', 'Camera Offline / No Signal', 'DVR / NVR Recording Issue', 'Mobile App / Remote View', 'Power Supply / Cabling', 'Preventive Maintenance', 'New Installation'];
const steps = [
  [<NotebookPen />, 'Register Complaint', 'Share your contact details, location and a description of the issue.'],
  [<ClipboardCheck />, 'Review Request', 'Our team reviews your request and assigns a technician.'],
  [<Wrench />, 'Technician Visit', 'A field specialist visits your site to inspect and repair the system.'],
  [<CircleCheck />, 'Issue Resolved', 'We test the cameras and recording feeds with you after service.'],
];

function Tracker({ initialId, initialPhone }) {
  const [id, setId] = useState(initialId);
  const [phone, setPhone] = useState(initialPhone);
  const [job, setJob] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function check(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setJob(null);
    try {
      const result = await publicApi.track(id.trim().toUpperCase(), phone.trim());
      setJob(result.data);
    } catch (err) {
      setError(err.response?.status === 404 ? 'Check your ticket ID and registered mobile number.' : 'Unable to check the ticket. Please try again later.');
    } finally { setBusy(false); }
  }
  return <form onSubmit={check}>
    <h2>Track Your Complaint</h2>
    <p>Enter your ticket ID and registered mobile number to check service progress.</p>
    <fieldset disabled={busy} onChange={() => { setJob(null); setError(''); }}>
      <label>Ticket ID<input required value={id} onChange={e => setId(e.target.value)} placeholder="JOB-YYYYMMDD-001" /></label>
      <label>Registered mobile number<input required type="tel" value={phone} onChange={e => setPhone(e.target.value)} /></label>
    </fieldset>
    <button className="desk-primary" disabled={busy}><Search />{busy ? 'Checking...' : 'Check Status'}</button>
    {error && <p role="alert">{error}</p>}
    {job && <div className="desk-result" role="status"><b>{job.job_id}</b> · {serviceProgress(job).label}</div>}
  </form>;
}

function Registration({ track }) {
  const [category, setCategory] = useState(categories[0]);
  const [phone, setPhone] = useState('');
  const [photoFile, setPhotoFile] = useState(null);
  const [params] = useSearchParams();
  const [company, setCompany] = useState(params.get('company_code') || params.get('company') || '');
  const [form, setForm] = useState({
    customer_name: '',
    location: '',
    site_type: 'Residence',
    map_location: '',
    complaint: '',
    priority: 'medium',
    photo_url: '',
  });
  const [uploading, setUploading] = useState(false);
  const [locating, setLocating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [createdResult, setCreatedResult] = useState(null);

  const handlePhoneLookup = async (phoneNumber) => {
    const cleanPhone = phoneNumber.trim();
    if (!cleanPhone || cleanPhone.length < 10) return;
    try {
      const res = await publicApi.lookupCustomer(cleanPhone, company.trim() || undefined);
      if (res.data?.found) {

        setForm((prev) => ({
          ...prev,
          customer_name: res.data.customer_name || prev.customer_name,
          location: res.data.location || prev.location,
          site_type: res.data.site_type || prev.site_type,
        }));
      }
    } catch (err) {
      console.error('Lookup failed', err);
    }
  };

  const handlePhoneChange = (e) => {
    const val = e.target.value;
    setPhone(val);
    if (val.length === 10) {
      handlePhoneLookup(val);
    }
  };

  const handlePhotoUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setError('');
    setPhotoFile(null);
    setForm(prev => ({ ...prev, photo_url: '' }));
    e.target.value = '';
    if (!['image/jpeg','image/png'].includes(file.type) || file.size > 5 * 1024 * 1024) {
      setError('Choose a JPG or PNG image up to 5 MB.');
      return;
    }
    setUploading(true);
    try {
      const res = await publicApi.uploadPhoto(file);
      if (!res.data?.photo_url) throw new Error('Upload failed');
      setPhotoFile(file);
      if (res.data.photo_url) {
        setForm((prev) => ({ ...prev, photo_url: res.data.photo_url }));
      }
    } catch {
      setError('Photo upload failed. You can still submit without photo.');
    } finally {
      setUploading(false);
    }
  };

  const useCurrentLocation = () => {
    setError('');
    if (!navigator.geolocation) {
      setError('Location is not supported on this phone/browser.');
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude } = position.coords;
        const locationText = `${latitude.toFixed(6)},${longitude.toFixed(6)}`;
        setForm((prev) => ({ ...prev, location: prev.location.trim() || locationText, map_location: locationText }));
        setLocating(false);
      },
      () => {
        setError('Unable to get current location. Please allow location permission or type your address.');
        setLocating(false);
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 }
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (uploading || locating || submitting) return;
    if (!form.location.trim()) { setError('Please enter the service location.'); return; }
    if (!/^\d{10}$/.test(phone.trim())) {
      setError('Please enter a valid 10-digit mobile number.');
      return;
    }
    if (!form.customer_name.trim()) {
      setError('Please enter your name.');
      return;
    }
    if (!form.complaint.trim()) {
      setError('Please describe your issue or service request.');
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        company_code: company.trim() || undefined,
        phone_number: phone.trim(),
        customer_name: form.customer_name.trim(),
        location: form.location.trim(),
        site_type: form.site_type,
        map_location: form.map_location || null,
        work_type: category === 'New Installation' ? 'installation' : category === 'Preventive Maintenance' ? 'maintenance' : 'complaint',
        complaint: categories.slice(1, 5).includes(category) ? category + ': ' + form.complaint.trim() : form.complaint.trim(),
        priority: form.priority,
        photo_url: form.photo_url,
      };
      const res = await publicApi.registerComplaint(payload);
      if (res.data?.success) {
        setCreatedResult(res.data);
      } else setError('Could not confirm registration. Check your ticket before retrying.');
    } catch (err) {
      setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Failed to register complaint. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const field = key => ({ value: form[key], onChange: e => setForm({ ...form, [key]: e.target.value }) });
  if (createdResult) return <div className="desk-success" role="status">
    <CircleCheck size={42} /><h2>Service Request Received</h2>
    <p>Your ticket <b>{createdResult.job_id}</b> has been registered. Our team will contact you to confirm your visit.</p>
    <button className="desk-primary" onClick={() => track(createdResult.job_id, phone)}>Track this ticket <ArrowRight /></button>
    <button type="button" onClick={() => track('', '')}>Register another complaint</button>
  </div>;
  return <form onSubmit={handleSubmit}>
    <h2>Register Service Complaint</h2>
    <p>Share your contact details and issue below so we can dispatch the right technician.</p>
    <fieldset disabled={submitting}>
      <label>Customer Name *<span><UserRound /><input required autoComplete="name" placeholder="Your full name" {...field('customer_name')} /></span></label>
      <label>Company code<span><input value={company} onChange={e => setCompany(e.target.value)} placeholder="Service provider code" /></span></label>
      <label>Mobile Number *<span><Phone /><input required type="tel" autoComplete="tel-national" placeholder="9876543210" maxLength={10} value={phone} onChange={handlePhoneChange} /></span></label>
      <div className="desk-wide">
        <div className="desk-location"><label htmlFor="site-address">Service Location *</label>
          <button type="button" disabled={locating} onClick={useCurrentLocation}><LocateFixed />{locating ? 'Locating...' : 'Use Current Location'}</button></div>
        <span><MapPin /><input id="site-address" required placeholder="Street, landmark and city" {...field('location')} /></span>
        {form.map_location && <button type="button" onClick={() => setForm({...form, map_location:'', location:form.location === form.map_location ? '' : form.location})}>GPS attached <X /></button>}
      </div>
      <label>Complaint Category<select value={category} onChange={e => setCategory(e.target.value)}>{categories.map(c => <option key={c}>{c}</option>)}</select></label>
      <label>Site Type<select {...field('site_type')}><option>Residence</option><option>Office</option><option>Commercial</option><option>Retail Store</option><option value="Industrial">Warehouse / Industrial</option></select></label>
      <label className="desk-wide">Issue Description *<textarea required rows={4} placeholder="Describe the issue you are experiencing..." {...field('complaint')} /></label>
      <div className="desk-wide">Photo Attachment (Optional)
        {photoFile ? <button className="desk-upload" type="button" onClick={() => { setPhotoFile(null); setForm({...form, photo_url:''}); }}><X /> Remove {photoFile.name}</button> :
          <label className="desk-upload"><CloudUpload />{uploading ? 'Uploading...' : 'Attach a JPG or PNG up to 5 MB'}<b>Browse</b><input type="file" aria-label="Attach photo" disabled={uploading} accept="image/jpeg,image/png" onChange={handlePhotoUpload} /></label>}
      </div>
    </fieldset>
    {error && <p role="alert">{error}</p>}
    <button className="desk-primary" disabled={uploading || locating || submitting}><Wrench />{submitting ? 'Submitting...' : 'Request Service'}</button>
  </form>;
}

export default function PublicComplaintPage() {
  const journey = useRef(null);
  useEffect(() => {
    if (!window.IntersectionObserver) return;
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('journey-visible');
        observer.disconnect();
      }
    }, { threshold: 0.15 });
    observer.observe(journey.current);
    return () => observer.disconnect();
  }, []);
  const [ticket, setTicket] = useState(null);
  const [revision, setRevision] = useState(0);
  function track(id, phone) {
    if (!id) setRevision(v => v + 1);
    setTicket(id || phone ? { id, phone } : null);
    document.getElementById('service-form')?.scrollIntoView();
  }
  return <div className="service-desk">
    <header><div><Link to="/"><img src={fieldNexaLogo} alt="FieldNexa" /></Link><span>Customer Support Desk</span>
      <button onClick={() => { setTicket(ticket ? null : { id:'', phone:'' }); document.getElementById('service-form').scrollIntoView(); }}><Search />{ticket ? 'Register Complaint' : 'Track Complaint'}</button>
    </div></header>
    <main>
      <section className="desk-hero"><div>
        <strong><Wrench /> Intelligent Doorstep Service</strong>
        <h1>Need a fix? We're here to help.</h1>
        <p>Tell us what's wrong with your security system. Our service team will take it from there.</p>
        <div><span><BadgeCheck /> Certified Field Technicians</span><span><CalendarClock /> Prompt Doorstep Dispatch</span></div>
      </div><DoorstepScene /></section>
      <section id="service-form">
        <div hidden={!!ticket}><Registration key={revision} track={track} /></div>
        {ticket && <><Tracker initialId={ticket.id} initialPhone={ticket.phone} /><button onClick={() => setTicket(null)}>Back to complaint registration</button></>}
      </section>
      <section ref={journey} className="desk-steps"><h2>How We Resolve Your Request</h2>
        <p>Four steps from registration to resolution.</p>
        <ol>{steps.map(([icon,title,copy],i) => <li key={title}>{icon}<small>Step {i+1}</small><h3>{title}</h3><p>{copy}</p></li>)}</ol>
      </section>
    </main>
    <footer><div>FieldNexa Customer Care · Security Installation &amp; Field Service<Link to="/login">Staff / Admin Login <ArrowRight /></Link></div></footer>
  </div>;
}


