// screens/tabs/DashboardTab.js - Updated with Premium Design & Insights
import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { API_URL } from '../../config';

const DashboardTab = () => {
  const navigation = useNavigation();
  const [routes, setRoutes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [stats, setStats] = useState({
    totalDeliveries: 0,
    completedToday: 0,
    onTimePercentage: 0,
    totalDistance: 0,
    fuelSaved: 0,
    efficiencyScore: 0
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const userId = await AsyncStorage.getItem('user_id');
      if (!userId) return;

      const userIdInt = parseInt(userId);

      // Fetch routes
      const routesResponse = await fetch(`${API_URL}/api/routes/agent/${userIdInt}`);
      const routesData = await routesResponse.json();

      if (routesData.success) {
        setRoutes(routesData.routes || []);
      }

      // Fetch performance stats
      const statsResponse = await fetch(`${API_URL}/api/driver/performance/${userIdInt}`);
      const statsData = await statsResponse.json();

      if (statsData.success) {
        const perf = statsData.performance;
        setStats({
          totalDeliveries: perf.totalDeliveries || 0,
          completedToday: routesData.routes?.filter(r => r.status === 'completed' || r.status === 'verified').length || 0,
          onTimePercentage: perf.onTimePercentage || 0,
          totalDistance: perf.totalDistance || 0,
          fuelSaved: perf.fuelSaved || 0,
          efficiencyScore: perf.performanceScore || 0
        });
      }
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  const startRoute = (route) => {
    navigation.navigate('RouteDetails', { routeData: route });
  };

  const renderRouteItem = ({ item }) => {
    const statusColors = {
      assigned: '#FF9500',
      in_progress: '#34C759',
      completed: '#007AFF',
      verified: '#5856D6',
    };

    return (
      <TouchableOpacity
        style={styles.routeItem}
        onPress={() => startRoute(item)}
      >
        <View style={styles.routeHeader}>
          <View>
            <Text style={styles.routeName}>Route #{item.id}</Text>
            <Text style={styles.routeTime}>{new Date(item.created_at).toLocaleDateString()}</Text>
          </View>
          <View style={[styles.statusBadge, { backgroundColor: statusColors[item.status] || '#8E8E93' }]}>
            <Text style={styles.statusText}>{item.status?.replace('_', ' ').toUpperCase()}</Text>
          </View>
        </View>

        <View style={styles.locationContainer}>
          <View style={styles.locationRow}>
            <View style={[styles.dot, { backgroundColor: '#34C759' }]} />
            <Text style={styles.locationText} numberOfLines={1}>{item.start_name}</Text>
          </View>
          <View style={styles.locationLine} />
          <View style={styles.locationRow}>
            <View style={[styles.dot, { backgroundColor: '#FF3B30' }]} />
            <Text style={styles.locationText} numberOfLines={1}>{item.end_name}</Text>
          </View>
        </View>

        <View style={styles.routeFooter}>
          {item.distance && (
            <View style={styles.footerItem}>
              <Text style={styles.footerLabel}>Distance</Text>
              <Text style={styles.footerValue}>{item.distance} km</Text>
            </View>
          )}
          {item.estimated_time && (
            <View style={styles.footerItem}>
              <Text style={styles.footerLabel}>Est. Time</Text>
              <Text style={styles.footerValue}>{item.estimated_time} m</Text>
            </View>
          )}
          <TouchableOpacity
            style={styles.goButton}
            onPress={() => startRoute(item)}
          >
            <Text style={styles.buttonText}>Details</Text>
          </TouchableOpacity>
        </View>
      </TouchableOpacity>
    );
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#007AFF" />
        <Text style={styles.loadingText}>Syncing your operations...</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <FlatList
        ListHeaderComponent={
          <>
            <View style={styles.header}>
              <View>
                <Text style={styles.welcomeText}>Hello, Agent</Text>
                <Text style={styles.title}>Dashboard</Text>
              </View>
              <View style={styles.scoreContainer}>
                <Text style={styles.scoreValue}>{stats.efficiencyScore}</Text>
                <Text style={styles.scoreLabel}>Efficiency</Text>
              </View>
            </View>

            <View style={styles.statsContainer}>
              <View style={[styles.statCard, { backgroundColor: '#007AFF' }]}>
                <Text style={styles.statValueWhite}>{stats.totalDeliveries}</Text>
                <Text style={styles.statLabelWhite}>Total Jobs</Text>
              </View>
              <View style={[styles.statCard, { backgroundColor: '#34C759' }]}>
                <Text style={styles.statValueWhite}>{stats.onTimePercentage.toFixed(0)}%</Text>
                <Text style={styles.statLabelWhite}>On-Time</Text>
              </View>
              <View style={[styles.statCard, { backgroundColor: '#FF9500' }]}>
                <Text style={styles.statValueWhite}>{stats.completedToday}</Text>
                <Text style={styles.statLabelWhite}>Today</Text>
              </View>
            </View>

            <View style={styles.insightsRow}>
              <View style={styles.insightCard}>
                <Text style={styles.insightIcon}>📏</Text>
                <View>
                  <Text style={styles.insightValue}>{stats.totalDistance} km</Text>
                  <Text style={styles.insightLabel}>Total Distance</Text>
                </View>
              </View>
              <View style={styles.insightCard}>
                <Text style={styles.insightIcon}>⛽</Text>
                <View>
                  <Text style={styles.insightValue}>{stats.fuelSaved} L</Text>
                  <Text style={styles.insightLabel}>Fuel Saved</Text>
                </View>
              </View>
            </View>

            <View style={styles.sectionHeader}>
              <Text style={styles.sectionTitle}>Active Routes</Text>
              <TouchableOpacity onPress={onRefresh}>
                <Text style={styles.refreshText}>Refresh</Text>
              </TouchableOpacity>
            </View>
          </>
        }
        data={routes}
        renderItem={renderRouteItem}
        keyExtractor={(item) => item.id.toString()}
        style={styles.list}
        contentContainerStyle={{ paddingBottom: 100 }}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Text style={styles.emptyText}>No routes assigned yet</Text>
          </View>
        }
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F2F2F7',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F2F2F7',
  },
  loadingText: {
    marginTop: 12,
    fontSize: 15,
    color: '#8E8E93',
    fontWeight: '500',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingTop: 60,
    paddingBottom: 25,
    backgroundColor: '#FFF',
    borderBottomLeftRadius: 30,
    borderBottomRightRadius: 30,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.05,
    shadowRadius: 10,
    elevation: 5,
  },
  welcomeText: {
    fontSize: 16,
    color: '#8E8E93',
    fontWeight: '500',
  },
  title: {
    fontSize: 32,
    fontWeight: '800',
    color: '#1C1C1E',
    letterSpacing: -0.5,
  },
  scoreContainer: {
    backgroundColor: '#F2F2F7',
    padding: 12,
    borderRadius: 18,
    alignItems: 'center',
    minWidth: 80,
  },
  scoreValue: {
    fontSize: 22,
    fontWeight: '800',
    color: '#007AFF',
  },
  scoreLabel: {
    fontSize: 10,
    fontWeight: '700',
    color: '#8E8E93',
    textTransform: 'uppercase',
  },
  statsContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingHorizontal: 15,
    marginTop: -20,
    marginBottom: 20,
    zIndex: 10,
  },
  statCard: {
    flex: 1,
    paddingVertical: 20,
    borderRadius: 20,
    marginHorizontal: 5,
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.15,
    shadowRadius: 12,
    elevation: 8,
  },
  statValueWhite: {
    fontSize: 28,
    fontWeight: '800',
    color: '#FFF',
  },
  statLabelWhite: {
    fontSize: 11,
    fontWeight: '600',
    color: 'rgba(255,255,255,0.8)',
    marginTop: 2,
    textTransform: 'uppercase',
  },
  insightsRow: {
    flexDirection: 'row',
    paddingHorizontal: 20,
    gap: 12,
    marginBottom: 25,
  },
  insightCard: {
    flex: 1,
    backgroundColor: '#FFF',
    padding: 16,
    borderRadius: 20,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    borderWidth: 1,
    borderColor: '#E5E5EA',
  },
  insightIcon: {
    fontSize: 24,
  },
  insightValue: {
    fontSize: 17,
    fontWeight: '700',
    color: '#1C1C1E',
  },
  insightLabel: {
    fontSize: 11,
    color: '#8E8E93',
    fontWeight: '500',
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    marginBottom: 15,
  },
  sectionTitle: {
    fontSize: 22,
    fontWeight: '700',
    color: '#1C1C1E',
  },
  refreshText: {
    color: '#007AFF',
    fontWeight: '600',
  },
  list: {
    flex: 1,
  },
  routeItem: {
    backgroundColor: '#FFF',
    padding: 20,
    marginHorizontal: 20,
    marginBottom: 16,
    borderRadius: 24,
    borderWidth: 1,
    borderColor: '#E5E5EA',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius: 8,
    elevation: 2,
  },
  routeHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 20,
  },
  routeName: {
    fontSize: 18,
    fontWeight: '700',
    color: '#1C1C1E',
  },
  routeTime: {
    fontSize: 13,
    color: '#8E8E93',
    marginTop: 2,
  },
  statusBadge: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 12,
  },
  statusText: {
    color: '#FFF',
    fontSize: 10,
    fontWeight: '800',
  },
  locationContainer: {
    marginBottom: 20,
  },
  locationRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  locationText: {
    fontSize: 15,
    color: '#3A3A3C',
    fontWeight: '500',
    flex: 1,
  },
  locationLine: {
    width: 2,
    height: 15,
    backgroundColor: '#E5E5EA',
    marginLeft: 3,
    marginVertical: 2,
  },
  routeFooter: {
    flexDirection: 'row',
    alignItems: 'center',
    borderTopWidth: 1,
    borderTopColor: '#F2F2F7',
    paddingTop: 15,
  },
  footerItem: {
    flex: 1,
  },
  footerLabel: {
    fontSize: 11,
    color: '#8E8E93',
    fontWeight: '600',
    textTransform: 'uppercase',
  },
  footerValue: {
    fontSize: 15,
    fontWeight: '700',
    color: '#1C1C1E',
  },
  goButton: {
    backgroundColor: '#007AFF',
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 14,
  },
  buttonText: {
    color: '#FFF',
    fontWeight: '700',
    fontSize: 14,
  },
  emptyContainer: {
    padding: 60,
    alignItems: 'center',
  },
  emptyText: {
    fontSize: 16,
    color: '#8E8E93',
    fontWeight: '500',
  },
});

export default DashboardTab;