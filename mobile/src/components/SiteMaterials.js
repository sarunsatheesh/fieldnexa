import React, { useState } from 'react';
import { Alert, Modal, ScrollView, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { jobsApi } from '../api';

const blank = () => ({ name: '', quantity: '1', unit: 'Pcs', notes: '' });

export default function SiteMaterials({ job, styles, onSaved, editable }) {
  const [draft, setDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const sheet = job.site_materials;
  const change = (index, key, value) => setDraft(previous => ({
    ...previous, items: previous.items.map((item, i) => i === index ? { ...item, [key]: value } : item),
  }));
  const save = async () => {
    if (busy || !draft) return;
    const items = draft.items.map(item => ({ name: item.name.trim(), quantity: Number(item.quantity), unit: item.unit.trim(), notes: item.notes.trim() }));
    if (items.some(item => !item.name || !item.unit || !Number.isFinite(item.quantity) || item.quantity <= 0 || item.quantity > 100000)) {
      Alert.alert('Check materials', 'Each material needs a name, unit, and a positive quantity up to 100,000.');
      return;
    }
    if (!items.length && sheet?.items.length) {
      Alert.alert('Materials list is empty', 'Add an item or use Confirm No Materials to clear the list.');
      return;
    }
    await submit(items);
  };
  const submit = async items => {
    setBusy(true);
    try {
      const { data } = await jobsApi.saveSiteMaterials(job.job_id, { revision: draft.revision, items });
      onSaved(data);
      setDraft(null);
    } catch (error) {
      const detail = error.response?.data?.detail;
      Alert.alert('Could not save materials', typeof detail === 'string' ? detail : 'Check the material details and try again.');
    } finally { setBusy(false); }
  };

  return <View style={styles.card}>
    <Text style={styles.sectionTitle}>Materials Needed</Text>
    {!sheet?.items.length && <Text style={styles.updateNotes}>{sheet ? 'No materials needed' : 'Not recorded yet'}</Text>}
    {sheet?.items.map((item, index) => <Text key={index} style={styles.updateNotes}>
      {item.name} · {item.quantity} {item.unit}{item.notes ? ` · ${item.notes}` : ''}
    </Text>)}
    {editable && <TouchableOpacity style={styles.updateBtn} onPress={() => setDraft({
      revision: sheet?.revision || 0,
      items: sheet?.items.length ? sheet.items.map(item => ({ ...item, quantity: String(item.quantity) })) : [blank()],
    })}><Text style={styles.updateBtnText}>{sheet ? 'Edit Materials Needed' : 'Record Materials Needed'}</Text></TouchableOpacity>}
    <Modal visible={!!draft} animationType="slide" transparent onRequestClose={() => { if (!busy) setDraft(null); }}>
      <View style={styles.modalOverlay}><View style={styles.modalSheet}>
        <ScrollView contentContainerStyle={styles.modalContent} keyboardShouldPersistTaps="handled">
          <Text style={styles.modalTitle}>Materials Needed</Text>
          {draft?.items.map((item, index) => <View key={index}>
            <Text style={styles.label}>Material {index + 1}</Text>
            {[
              ['name', 'Item name or model', 200], ['quantity', 'Quantity', 12],
              ['unit', 'Unit (Pcs, m, box)', 30], ['notes', 'Notes or specifications', 500],
            ].map(([key, label, max]) => <TextInput key={key} style={styles.input} placeholder={label}
              accessibilityLabel={`${label} for material ${index + 1}`} maxLength={max} editable={!busy}
              keyboardType={key === 'quantity' ? 'decimal-pad' : 'default'} value={item[key]}
              onChangeText={value => change(index, key, value)} />)}
            <TouchableOpacity style={styles.cancelBtn} disabled={busy} onPress={() => setDraft(previous => ({ ...previous, items: previous.items.filter((_, i) => i !== index) }))}>
              <Text style={styles.updateBtnText}>Remove Material</Text>
            </TouchableOpacity>
          </View>)}
          <TouchableOpacity style={styles.updateBtn} disabled={busy || (draft?.items.length || 0) >= 50} onPress={() => setDraft(previous => ({ ...previous, items: [...previous.items, blank()] }))}>
            <Text style={styles.updateBtnText}>Add Material</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.updateBtn} disabled={busy || !draft?.items.length} onPress={save}><Text style={styles.updateBtnText}>{busy ? 'Saving...' : 'Save Materials'}</Text></TouchableOpacity>
          {!draft?.items.length && <TouchableOpacity style={styles.updateBtn} disabled={busy} onPress={() => submit([])}><Text style={styles.updateBtnText}>Confirm No Materials</Text></TouchableOpacity>}
          <TouchableOpacity style={styles.cancelBtn} disabled={busy} onPress={() => setDraft(null)}><Text style={styles.updateBtnText}>Cancel</Text></TouchableOpacity>
        </ScrollView>
      </View></View>
    </Modal>
  </View>;
}
