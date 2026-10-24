import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native';
import Icon from '@expo/vector-icons/MaterialIcons';
import { customersApi } from '../api';
import { callPhone, openWhatsApp } from '../utils/contactActions';
import { colors, radius, spacing } from '../theme';

export default function CustomersScreen() {
  const [customers, setCustomers] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await customersApi.list({ limit: 200 });
      setCustomers(Array.isArray(res.data) ? res.data : []);
    } catch (error) {
      console.warn('Customer load failed', error?.response?.data || error?.message || error);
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
    if (!needle) return customers;
    return customers.filter((customer) => {
      const haystack = [
        customer.customer_name,
        customer.phone_number,
        customer.location,
        customer.customer_key,
        customer.email,
      ].filter(Boolean).join(' ').toLowerCase();
      return haystack.includes(needle);
    });
  }, [customers, query]);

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
        <Text style={styles.title}>Customers</Text>
        <Text style={styles.subtitle}>{filtered.length} customer records</Text>
      </View>

      <View style={styles.searchBox}>
        <Icon name="search" size={20} color={colors.textMuted} />
        <TextInput
          value={query}
          onChangeText={setQuery}
          placeholder="Search name, phone, location"
          placeholderTextColor={colors.textMuted}
          style={styles.searchInput}
          autoCapitalize="none"
        />
      </View>

      {filtered.length === 0 ? (
        <View style={styles.emptyCard}>
          <Text style={styles.emptyTitle}>No customers found</Text>
          <Text style={styles.emptyText}>Pull down to refresh or try another search.</Text>
        </View>
      ) : filtered.map((customer) => (
        <View key={customer.customer_id || customer.customer_key || customer.phone_number} style={styles.card}>
          <View style={styles.cardTop}>
            <View style={styles.avatar}>
              <Text style={styles.avatarText}>{customer.customer_name?.[0] || 'C'}</Text>
            </View>
            <View style={styles.customerInfo}>
              <Text style={styles.name}>{customer.customer_name || 'Unnamed customer'}</Text>
              <Text style={styles.meta}>{customer.phone_number || 'No phone'}</Text>
              <Text style={styles.meta}>{customer.location || 'No location saved'}</Text>
            </View>
          </View>

          {customer.customer_key ? <Text style={styles.key}>Customer Key: {customer.customer_key}</Text> : null}
          {customer.address ? <Text style={styles.detail}>{customer.address}</Text> : null}

          <View style={styles.actions}>
            <TouchableOpacity style={styles.actionBtn} onPress={() => callPhone(customer.phone_number)}>
              <Icon name="call" size={17} color={colors.accent} />
              <Text style={styles.actionText}>Call</Text>
            </TouchableOpacity>
            <TouchableOpacity style={styles.actionBtn} onPress={() => openWhatsApp(customer.phone_number)}>
              <Icon name="chat" size={17} color={colors.accent} />
              <Text style={styles.actionText}>WhatsApp</Text>
            </TouchableOpacity>
          </View>
        </View>
      ))}
      <View style={styles.bottomSpace} />
    </ScrollView>
  );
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
  avatar: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.accentDim,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: spacing.md,
  },
  avatarText: { color: colors.accent, fontWeight: '800', fontSize: 18 },
  customerInfo: { flex: 1 },
  name: { color: colors.text, fontWeight: '800', fontSize: 16 },
  meta: { color: colors.textSecondary, fontSize: 13, marginTop: 2 },
  key: { color: colors.accent, fontSize: 12, fontWeight: '700', marginTop: spacing.md },
  detail: { color: colors.textSecondary, fontSize: 13, marginTop: spacing.xs },
  actions: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.md },
  actionBtn: {
    flex: 1,
    flexDirection: 'row',
    gap: spacing.xs,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderColor: colors.accent,
    borderRadius: radius.md,
    paddingVertical: 9,
  },
  actionText: { color: colors.accent, fontWeight: '700', fontSize: 13 },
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
