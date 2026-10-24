import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import Icon from '@expo/vector-icons/MaterialIcons';
import { inventoryApi } from '../api';
import { colors, radius, spacing } from '../theme';

export default function InventoryScreen() {
  const [items, setItems] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await inventoryApi.list();
      setItems(Array.isArray(res.data) ? res.data : []);
    } catch (error) {
      console.warn('Inventory load failed', error?.response?.data || error?.message || error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return items;
    return items.filter((item) => {
      const haystack = [
        item.barcode,
        item.model_number,
        item.serial_number,
        item.item_name,
        item.category,
        item.status,
      ].filter(Boolean).join(' ').toLowerCase();
      return haystack.includes(needle);
    });
  }, [items, query]);

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={colors.accent} size="large" />
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.container}
      keyboardShouldPersistTaps="handled"
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
    >
      <View style={styles.header}>
        <Text style={styles.title}>Inventory</Text>
        <Text style={styles.subtitle}>{filtered.length} stock items</Text>
      </View>

      <View style={styles.searchBox}>
        <Icon name="search" size={20} color={colors.textMuted} />
        <TextInput
          value={query}
          onChangeText={setQuery}
          placeholder="Search barcode, model, serial"
          placeholderTextColor={colors.textMuted}
          style={styles.searchInput}
          autoCapitalize="none"
        />
      </View>

      {filtered.length === 0 ? (
        <View style={styles.emptyCard}>
          <Text style={styles.emptyTitle}>No inventory found</Text>
          <Text style={styles.emptyText}>Pull down to refresh or try another search.</Text>
        </View>
      ) : filtered.map((item) => (
        <View key={item.barcode || item.inventory_id || `${item.model_number}-${item.serial_number}`} style={styles.card}>
          <View style={styles.cardTop}>
            <View style={styles.iconWrap}>
              <Icon name="inventory-2" size={22} color={colors.accent} />
            </View>
            <View style={styles.itemInfo}>
              <Text style={styles.name}>{item.item_name || item.model_number || 'Inventory item'}</Text>
              <Text style={styles.meta}>Model: {item.model_number || '-'}</Text>
              <Text style={styles.meta}>Serial: {item.serial_number || '-'}</Text>
            </View>
            <View style={[styles.statusBadge, { borderColor: getStatusColor(item.status), backgroundColor: `${getStatusColor(item.status)}18` }]}>
              <Text style={[styles.statusText, { color: getStatusColor(item.status) }]}>{item.status || 'stock'}</Text>
            </View>
          </View>
          <View style={styles.details}>
            <Text style={styles.detail}>Barcode: {item.barcode || '-'}</Text>
            <Text style={styles.detail}>Category: {item.category || '-'}</Text>
            <Text style={styles.detail}>Location: {item.location || item.assigned_to || '-'}</Text>
          </View>
        </View>
      ))}
      <View style={styles.bottomSpace} />
    </ScrollView>
  );
}

function getStatusColor(status) {
  const value = String(status || '').toLowerCase();
  if (value.includes('assign') || value.includes('used')) return colors.warning;
  if (value.includes('fault') || value.includes('damage')) return colors.danger;
  return colors.success;
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg },
  center: { flex: 1, backgroundColor: colors.bg, alignItems: 'center', justifyContent: 'center' },
  header: { padding: spacing.xl, paddingBottom: spacing.md },
  title: { color: colors.text, fontSize: 24, fontWeight: '800' },
  subtitle: { color: colors.textMuted, fontSize: 13, marginTop: 3 },
  searchBox: {
    marginHorizontal: spacing.base,
    marginBottom: spacing.md,
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: radius.lg,
    paddingHorizontal: spacing.base,
    flexDirection: 'row',
    alignItems: 'center',
  },
  searchInput: { flex: 1, color: colors.text, paddingVertical: 12, paddingLeft: spacing.sm, fontSize: 15 },
  card: {
    backgroundColor: colors.surface,
    marginHorizontal: spacing.base,
    marginBottom: spacing.md,
    padding: spacing.base,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
  },
  cardTop: { flexDirection: 'row', alignItems: 'center' },
  iconWrap: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: colors.accentDim,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: spacing.md,
  },
  itemInfo: { flex: 1 },
  name: { color: colors.text, fontWeight: '800', fontSize: 15 },
  meta: { color: colors.textSecondary, fontSize: 12, marginTop: 2 },
  statusBadge: { borderWidth: 1, borderRadius: radius.full, paddingHorizontal: 8, paddingVertical: 3 },
  statusText: { fontSize: 10, fontWeight: '800', textTransform: 'uppercase' },
  details: { marginTop: spacing.md, gap: spacing.xs },
  detail: { color: colors.textSecondary, fontSize: 13 },
  emptyCard: {
    margin: spacing.base,
    padding: spacing.xl,
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
  },
  emptyTitle: { color: colors.text, fontWeight: '800', fontSize: 16 },
  emptyText: { color: colors.textMuted, marginTop: 4, textAlign: 'center' },
  bottomSpace: { height: 24 },
});
