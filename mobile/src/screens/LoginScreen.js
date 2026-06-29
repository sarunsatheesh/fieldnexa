import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  Alert,
  ActivityIndicator,
  StatusBar,
  KeyboardAvoidingView,
  Platform,
  Image,
} from 'react-native';
import * as Location from 'expo-location';
import * as ImagePicker from 'expo-image-picker';
import { useAuth } from '../context/AuthContext';
import { colors, spacing, radius } from '../theme';
import fieldNexaLogo from '../../assets/fieldnexa-logo.png';

export default function LoginScreen() {
  const { login } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const getLoginErrorMessage = (err) => {
    if (err.response?.data?.detail) {
      return err.response.data.detail;
    }

    if (err.code === 'ECONNABORTED') {
      return 'The server took too long to respond. Please try again.';
    }

    if (err.request) {
      return 'Unable to reach the server. Check that the backend is running and accessible from this device.';
    }

    return 'Something went wrong while trying to log in.';
  };

  const captureLoginEvidence = async () => {
    const camera = await ImagePicker.requestCameraPermissionsAsync();
    if (camera.status !== 'granted') {
      Alert.alert('Camera Required', 'Please allow camera access so your login photo can be captured.');
      return null;
    }

    const photo = await ImagePicker.launchCameraAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.7,
      allowsEditing: false,
    });
    if (photo.canceled || !photo.assets?.length) {
      return null;
    }

    const location = await Location.requestForegroundPermissionsAsync();
    if (location.status !== 'granted') {
      Alert.alert('Location Required', 'Please allow location access so your login location can be recorded.');
      return null;
    }

    const currentLocation = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
    return {
      photoUri: photo.assets[0].uri,
      coords: currentLocation.coords,
    };
  };

  const handleLogin = async () => {
    if (!username || !password) {
      Alert.alert('Error', 'Please fill in all fields');
      return;
    }

    setLoading(true);
    try {
      await login(username, password, captureLoginEvidence);
    } catch (err) {
      Alert.alert('Login Failed', getLoginErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <StatusBar barStyle="dark-content" backgroundColor={colors.bg} />
      <View style={styles.card}>
        <Image source={fieldNexaLogo} style={styles.logoImage} resizeMode="contain" />
        <Text style={styles.subtitle}>Field Service Management</Text>
        <Text style={styles.tagline}>Technician Mobile App</Text>

        <View style={styles.form}>
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Username</Text>
            <TextInput
              style={styles.input}
              value={username}
              onChangeText={setUsername}
              placeholder="Enter username"
              placeholderTextColor={colors.textMuted}
              autoCapitalize="none"
              autoCorrect={false}
            />
          </View>
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Password</Text>
            <TextInput
              style={styles.input}
              value={password}
              onChangeText={setPassword}
              placeholder="Enter password"
              placeholderTextColor={colors.textMuted}
              secureTextEntry
            />
          </View>

          <TouchableOpacity style={styles.btn} onPress={handleLogin} disabled={loading} activeOpacity={0.8}>
            {loading ? (
              <ActivityIndicator color="#fff" />
            ) : (
              <Text style={styles.btnText}>Login</Text>
            )}
          </TouchableOpacity>
        </View>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.bg,
    justifyContent: 'center',
    padding: spacing.xl,
  },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    padding: spacing['2xl'],
    borderWidth: 1,
    borderColor: colors.border,
    shadowColor: colors.accent,
    shadowOpacity: 0.08,
    shadowRadius: 24,
    elevation: 3,
  },
  logoImage: {
    width: '100%',
    height: 78,
    marginBottom: spacing.md,
  },
  subtitle: {
    color: colors.textSecondary,
    textAlign: 'center',
    fontSize: 14,
  },
  tagline: {
    color: colors.textMuted,
    textAlign: 'center',
    fontSize: 12,
    marginBottom: spacing['2xl'],
  },
  form: {
    gap: spacing.base,
  },
  inputGroup: {
    gap: spacing.xs,
    marginBottom: spacing.sm,
  },
  label: {
    fontSize: 12,
    fontWeight: '600',
    color: colors.textSecondary,
    letterSpacing: 0.5,
    textTransform: 'uppercase',
  },
  input: {
    backgroundColor: '#ffffff',
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    padding: spacing.md,
    color: colors.text,
    fontSize: 15,
  },
  btn: {
    backgroundColor: colors.accent,
    borderRadius: radius.md,
    padding: spacing.md,
    alignItems: 'center',
    marginTop: spacing.sm,
  },
  btnText: {
    color: '#fff',
    fontWeight: '700',
    fontSize: 16,
  },
});
