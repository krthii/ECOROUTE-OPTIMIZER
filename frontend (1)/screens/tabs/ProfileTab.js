// Enhanced Professional Profile Screen with Analytics, FAQ, and More
import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ScrollView, Image, Alert, Linking } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { LinearGradient } from 'expo-linear-gradient';
import axios from 'axios';
import { API_URL } from '../../config';

const ProfileTab = ({ navigation }) => {
  const [userData, setUserData] = useState(null);
  const [stats, setStats] = useState({
    totalDeliveries: 0,
    completedDeliveries: 0,
    onTimePercentage: 0,
    rating: 0
  });
  const [expandedFAQ, setExpandedFAQ] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [hasPerformanceData, setHasPerformanceData] = useState(false);

  useEffect(() => {
    loadUserData();
    loadStats();
    loadNotifications();
  }, []);

  const loadUserData = async () => {
    try {
      const user = await AsyncStorage.getItem('userData');
      if (user) {
        setUserData(JSON.parse(user));
      }
    } catch (error) {
      console.error('Error loading user data:', error);
    }
  };

  const loadStats = async () => {
    try {
      const user = await AsyncStorage.getItem('userData');
      if (user) {
        const userData = JSON.parse(user);
        const response = await axios.get(`${API_URL}/api/driver/performance/${userData.id}`);
        if (response.data.success) {
          const perfData = response.data.performance;
          setStats(perfData);
          // Check if there's any actual performance data
          setHasPerformanceData(
            perfData.totalDeliveries > 0 ||
            perfData.completedDeliveries > 0
          );
        }
      }
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  };

  const loadNotifications = async () => {
    try {
      const userId = await AsyncStorage.getItem('user_id');
      if (userId) {
        const response = await axios.get(`${API_URL}/api/routes/agent/${userId}`);
        if (response.data.success) {
          // Filter for assigned and in_progress routes as notifications
          const activeRoutes = response.data.routes.filter(
            r => r.status === 'assigned' || r.status === 'in_progress'
          );
          setNotifications(activeRoutes);
        }
      }
    } catch (error) {
      console.error('Error loading notifications:', error);
    }
  };

  const handleLogout = async () => {
    Alert.alert(
      'Logout',
      'Are you sure you want to logout?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Logout',
          style: 'destructive',
          onPress: async () => {
            await AsyncStorage.clear();
            navigation.replace('Login');
          }
        }
      ]
    );
  };

  const faqData = [
    {
      question: 'How do I optimize my route?',
      answer: 'Go to Route Details and tap the "🚀 Optimize Route" button. The system will calculate the best routes based on distance, time, and road conditions.'
    },
    {
      question: 'What does the simulation feature do?',
      answer: 'The simulation allows you to test a route virtually before starting the actual delivery. It sends GPS updates to the server so you can see the route on the live tracking map.'
    },
    {
      question: 'How is my performance calculated?',
      answer: 'Your performance is based on total deliveries, completion rate, on-time delivery percentage, and overall rating from completed routes.'
    },
    {
      question: 'Can I pause a simulation?',
      answer: 'Yes! During simulation, you can pause, resume, or stop at any time using the control buttons.'
    },
    {
      question: 'What happens when I complete a route?',
      answer: 'You\'ll be asked to enter fuel consumed. The system logs your actual performance data to help improve future route predictions.'
    }
  ];

  const getInitials = (name) => {
    if (!name) return 'U';
    return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
  };

  const renderStatCard = (icon, label, value, color) => (
    <View style={[styles.statCard, { borderLeftColor: color }]}>
      <Text style={styles.statIcon}>{icon}</Text>
      <View style={styles.statContent}>
        <Text style={styles.statValue}>{value}</Text>
        <Text style={styles.statLabel}>{label}</Text>
      </View>
    </View>
  );

  const renderMenuItem = (icon, title, subtitle, onPress, color = '#667eea') => (
    <TouchableOpacity style={styles.menuItem} onPress={onPress} activeOpacity={0.7}>
      <View style={[styles.menuIconContainer, { backgroundColor: color + '15' }]}>
        <Text style={styles.menuIcon}>{icon}</Text>
      </View>
      <View style={styles.menuContent}>
        <Text style={styles.menuTitle}>{title}</Text>
        {subtitle && <Text style={styles.menuSubtitle}>{subtitle}</Text>}
      </View>
      <Text style={styles.menuArrow}>›</Text>
    </TouchableOpacity>
  );

  const renderFAQItem = (item, index) => (
    <TouchableOpacity
      key={index}
      style={styles.faqItem}
      onPress={() => setExpandedFAQ(expandedFAQ === index ? null : index)}
      activeOpacity={0.7}
    >
      <View style={styles.faqHeader}>
        <Text style={styles.faqQuestion}>{item.question}</Text>
        <Text style={styles.faqToggle}>{expandedFAQ === index ? '−' : '+'}</Text>
      </View>
      {expandedFAQ === index && (
        <Text style={styles.faqAnswer}>{item.answer}</Text>
      )}
    </TouchableOpacity>
  );

  return (
    <ScrollView style={styles.container} showsVerticalScrollIndicator={false}>
      {/* Header with Gradient */}
      <LinearGradient
        colors={['#667eea', '#764ba2']}
        style={styles.header}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
      >
        <View style={styles.avatarContainer}>
          <View style={styles.avatar}>
            <Text style={styles.avatarText}>{getInitials(userData?.full_name)}</Text>
          </View>
          <View style={styles.onlineBadge} />
        </View>
        <Text style={styles.userName}>{userData?.full_name || 'User'}</Text>
        <Text style={styles.userRole}>{userData?.role || 'Delivery Agent'}</Text>
        <Text style={styles.userEmail}>{userData?.email || 'agent@example.com'}</Text>
      </LinearGradient>

      {/* Performance Analytics */}


      {/* Account Section */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>👤 Account</Text>
        {userData && (
          renderMenuItem('📋', 'My Details', 'View and edit your profile', () => {
            Alert.alert('My Details', `Name: ${userData?.full_name}\nEmail: ${userData?.email}\nRole: ${userData?.role}`);
          }, '#667eea')
        )}
        {renderMenuItem('🔔', 'Notifications', `${notifications.length} active route${notifications.length !== 1 ? 's' : ''}`, () => {
          if (notifications.length === 0) {
            Alert.alert('Notifications', 'No new notifications.\n\nYou have no assigned or in-progress routes at the moment.');
          } else {
            const routeList = notifications.map(r => `• Route #${r.id} - ${r.status.toUpperCase()}`).join('\n');
            Alert.alert(
              'Active Routes',
              `You have ${notifications.length} active route${notifications.length !== 1 ? 's' : ''}:\n\n${routeList}\n\nGo to Routes tab to view details.`,
              [{ text: 'OK' }]
            );
          }
        }, '#8b5cf6')}

      </View>

      {/* App Information */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>ℹ️ App Information</Text>
        {renderMenuItem('📱', 'About App', 'Smart Route Optimization System v1.0', () => {
          Alert.alert(
            'About Smart Route Optimizer',
            'Version 1.0.0\n\nAn intelligent route optimization system using ML algorithms to provide the best delivery routes based on real-time conditions.\n\n© 2026 Smart Route Optimizer',
            [{ text: 'OK' }]
          );
        }, '#3b82f6')}
        {renderMenuItem('📄', 'Terms & Conditions', 'Read our terms of service', () => {
          Alert.alert(
            'Terms & Conditions',
            '1. Service Usage\nThis app is for authorized delivery agents only.\n\n2. Data Collection\nWe collect location data to optimize routes and track deliveries.\n\n3. Responsibilities\nAgents must complete routes safely and report accurate fuel consumption.\n\n4. Privacy\nYour data is protected and used only for route optimization.\n\nFor full terms, visit our website.',
            [{ text: 'Accept' }]
          );
        }, '#06b6d4')}
        {renderMenuItem('🛡️', 'Privacy Policy', 'How we handle your data', () => {
          Alert.alert(
            'Privacy Policy',
            'We respect your privacy:\n\n• Location data is used only for route tracking\n• Personal information is encrypted\n• Data is not shared with third parties\n• You can request data deletion anytime\n\nFor detailed policy, contact support.',
            [{ text: 'OK' }]
          );
        }, '#14b8a6')}
        {renderMenuItem('💬', 'Help & Support', 'Get help or contact us', () => {
          Alert.alert(
            'Help & Support',
            'Need assistance?\n\nEmail: support@smartroute.com\nPhone: +1 (555) 123-4567\n\nSupport Hours:\nMon-Fri: 9AM - 6PM\nSat-Sun: 10AM - 4PM',
            [
              { text: 'Cancel', style: 'cancel' },
              { text: 'Email Support', onPress: () => Linking.openURL('mailto:support@smartroute.com') }
            ]
          );
        }, '#10b981')}
      </View>

      {/* FAQ Section */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>❓ Frequently Asked Questions</Text>
        <View style={styles.faqContainer}>
          {faqData.map((item, index) => renderFAQItem(item, index))}
        </View>
      </View>

      {/* Logout Button */}
      <TouchableOpacity style={styles.logoutButton} onPress={handleLogout} activeOpacity={0.8}>
        <LinearGradient
          colors={['#ef4444', '#dc2626']}
          style={styles.logoutGradient}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 0 }}
        >
          <Text style={styles.logoutIcon}>🚪</Text>
          <Text style={styles.logoutText}>Logout</Text>
        </LinearGradient>
      </TouchableOpacity>

      {/* App Version Footer */}
      <View style={styles.footer}>
        <Text style={styles.footerText}>Smart Route Optimizer</Text>
        <Text style={styles.footerVersion}>Version 1.0.0 • Build 2026.01</Text>
        <Text style={styles.footerCopyright}>© 2026 All Rights Reserved</Text>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f7fa',
  },
  header: {
    paddingTop: 60,
    paddingBottom: 30,
    paddingHorizontal: 20,
    alignItems: 'center',
    borderBottomLeftRadius: 30,
    borderBottomRightRadius: 30,
  },
  avatarContainer: {
    position: 'relative',
    marginBottom: 15,
  },
  avatar: {
    width: 100,
    height: 100,
    borderRadius: 50,
    backgroundColor: 'rgba(255, 255, 255, 0.3)',
    borderWidth: 4,
    borderColor: 'white',
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarText: {
    fontSize: 36,
    fontWeight: 'bold',
    color: 'white',
  },
  onlineBadge: {
    position: 'absolute',
    bottom: 5,
    right: 5,
    width: 20,
    height: 20,
    borderRadius: 10,
    backgroundColor: '#10b981',
    borderWidth: 3,
    borderColor: 'white',
  },
  userName: {
    fontSize: 24,
    fontWeight: 'bold',
    color: 'white',
    marginBottom: 5,
  },
  userRole: {
    fontSize: 16,
    color: 'rgba(255, 255, 255, 0.9)',
    marginBottom: 3,
  },
  userEmail: {
    fontSize: 14,
    color: 'rgba(255, 255, 255, 0.8)',
  },
  section: {
    marginTop: 20,
    paddingHorizontal: 20,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 15,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1f2937',
    marginBottom: 15,
  },
  refreshButton: {
    fontSize: 14,
    color: '#667eea',
    fontWeight: '600',
  },
  statsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
  },
  statCard: {
    width: '48%',
    backgroundColor: 'white',
    borderRadius: 15,
    padding: 15,
    marginBottom: 12,
    flexDirection: 'row',
    alignItems: 'center',
    borderLeftWidth: 4,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius: 8,
    elevation: 2,
  },
  statIcon: {
    fontSize: 28,
    marginRight: 12,
  },
  statContent: {
    flex: 1,
  },
  statValue: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#1f2937',
  },
  statLabel: {
    fontSize: 12,
    color: '#6b7280',
    marginTop: 2,
  },
  menuItem: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 15,
    marginBottom: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 1,
  },
  menuIconContainer: {
    width: 45,
    height: 45,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 15,
  },
  menuIcon: {
    fontSize: 22,
  },
  menuContent: {
    flex: 1,
  },
  menuTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1f2937',
    marginBottom: 2,
  },
  menuSubtitle: {
    fontSize: 13,
    color: '#6b7280',
  },
  menuArrow: {
    fontSize: 24,
    color: '#d1d5db',
    fontWeight: '300',
  },
  faqContainer: {
    backgroundColor: 'white',
    borderRadius: 12,
    overflow: 'hidden',
  },
  faqItem: {
    borderBottomWidth: 1,
    borderBottomColor: '#f3f4f6',
  },
  faqHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 15,
  },
  faqQuestion: {
    flex: 1,
    fontSize: 15,
    fontWeight: '600',
    color: '#1f2937',
    paddingRight: 10,
  },
  faqToggle: {
    fontSize: 24,
    color: '#667eea',
    fontWeight: '300',
  },
  faqAnswer: {
    paddingHorizontal: 15,
    paddingBottom: 15,
    fontSize: 14,
    color: '#6b7280',
    lineHeight: 20,
  },
  logoutButton: {
    marginHorizontal: 20,
    marginTop: 30,
    marginBottom: 20,
    borderRadius: 12,
    overflow: 'hidden',
    shadowColor: '#ef4444',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 5,
  },
  logoutGradient: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 16,
  },
  logoutIcon: {
    fontSize: 20,
    marginRight: 10,
  },
  logoutText: {
    color: 'white',
    fontSize: 16,
    fontWeight: 'bold',
  },
  noDataContainer: {
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 40,
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 1,
  },
  noDataIcon: {
    fontSize: 48,
    marginBottom: 15,
  },
  noDataText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1f2937',
    marginBottom: 5,
  },
  noDataSubtext: {
    fontSize: 14,
    color: '#6b7280',
    textAlign: 'center',
  },
  footer: {
    alignItems: 'center',
    paddingVertical: 30,
    paddingBottom: 40,
  },
  footerText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#6b7280',
    marginBottom: 5,
  },
  footerVersion: {
    fontSize: 12,
    color: '#9ca3af',
    marginBottom: 3,
  },
  footerCopyright: {
    fontSize: 11,
    color: '#d1d5db',
  },
});

export default ProfileTab;