// screens/tabs/RoutesTab.js
import React, { useState, useCallback } from 'react';
import { View, Text, StyleSheet, FlatList, TouchableOpacity, ActivityIndicator, RefreshControl } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useFocusEffect } from '@react-navigation/native';
import { API_URL } from '../../config';

const RoutesTab = ({ navigation }) => {
  const [routes, setRoutes] = useState([]);
  const [loading, setLoading] = useState(false);

  const fetchRoutes = async () => {
    setLoading(true);
    try {
      const userId = await AsyncStorage.getItem('user_id');
      const idToUse = userId || '1'; // Fallback for dev

      const response = await axios.get(`${API_URL}/api/routes/agent/${idToUse}`);
      if (response.data.success) {
        setRoutes(response.data.routes);
      }
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  useFocusEffect(
    useCallback(() => {
      fetchRoutes();
    }, [])
  );

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return '#10b981';
      case 'in_progress': return '#3b82f6';
      case 'verified': return '#8b5cf6';
      default: return '#f59e0b';
    }
  };

  const renderItem = ({ item }) => (
    <TouchableOpacity
      style={styles.card}
      onPress={() => navigation.navigate('RouteDetails', { routeData: item })}
      activeOpacity={0.7}
    >
      <LinearGradient
        colors={['#ffffff', '#f8f9fa']}
        style={styles.cardGradient}
      >
        {/* Card Header */}
        <View style={styles.cardHeader}>
          <View style={styles.routeIdContainer}>
            <Text style={styles.routeIdLabel}>Route</Text>
            <Text style={styles.routeId}>#{item.id}</Text>
          </View>
          <View style={[styles.statusBadge, { backgroundColor: getStatusColor(item.status) }]}>
            <Text style={styles.statusText}>{item.status?.toUpperCase() || 'PENDING'}</Text>
          </View>
        </View>

        {/* Route Path */}
        <View style={styles.pathContainer}>
          <View style={styles.pathRow}>
            <View style={styles.startDot} />
            <Text style={styles.locationText} numberOfLines={1}>{item.start_name}</Text>
          </View>
          <View style={styles.pathLine} />
          <View style={styles.pathRow}>
            <View style={styles.endDot} />
            <Text style={styles.locationText} numberOfLines={1}>{item.end_name}</Text>
          </View>
        </View>

        {/* Metrics */}
        <View style={styles.metricsContainer}>
          {item.distance && (
            <View style={styles.metric}>
              <Text style={styles.metricIcon}>📏</Text>
              <Text style={styles.metricValue}>{item.distance} km</Text>
            </View>
          )}
          {item.estimated_time && (
            <View style={styles.metric}>
              <Text style={styles.metricIcon}>⏱️</Text>
              <Text style={styles.metricValue}>{item.estimated_time} min</Text>
            </View>
          )}
          <View style={styles.metric}>
            <Text style={styles.metricIcon}>📦</Text>
            <Text style={styles.metricValue}>Goods</Text>
          </View>
        </View>

        {/* View Details Button */}
        <TouchableOpacity style={styles.detailsButton}>
          <Text style={styles.detailsButtonText}>View Details →</Text>
        </TouchableOpacity>
      </LinearGradient>
    </TouchableOpacity>
  );

  return (
    <View style={styles.container}>
      {/* Header */}
      <LinearGradient
        colors={['#667eea', '#764ba2']}
        style={styles.header}
      >
        <Text style={styles.headerTitle}>My Routes</Text>
        <Text style={styles.headerSubtitle}>{routes.length} active assignments</Text>
      </LinearGradient>

      {/* Routes List */}
      {loading && routes.length === 0 ? (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#667eea" />
          <Text style={styles.loadingText}>Loading routes...</Text>
        </View>
      ) : (
        <FlatList
          data={routes}
          keyExtractor={(item) => item.id.toString()}
          renderItem={renderItem}
          contentContainerStyle={styles.list}
          refreshControl={<RefreshControl refreshing={loading} onRefresh={fetchRoutes} colors={['#667eea']} />}
          ListEmptyComponent={
            <View style={styles.emptyContainer}>
              <Text style={styles.emptyIcon}>📭</Text>
              <Text style={styles.emptyTitle}>No Routes Assigned</Text>
              <Text style={styles.emptyText}>You don't have any routes assigned yet.</Text>
            </View>
          }
        />
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  header: {
    paddingTop: 60,
    paddingBottom: 30,
    paddingHorizontal: 20,
  },
  headerTitle: {
    fontSize: 32,
    fontWeight: 'bold',
    color: 'white',
    marginBottom: 5,
  },
  headerSubtitle: {
    fontSize: 16,
    color: 'rgba(255, 255, 255, 0.8)',
  },
  list: {
    padding: 20,
    paddingTop: 10,
  },
  card: {
    marginBottom: 15,
    borderRadius: 16,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 5,
  },
  cardGradient: {
    padding: 20,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 15,
  },
  routeIdContainer: {
    flexDirection: 'row',
    alignItems: 'baseline',
  },
  routeIdLabel: {
    fontSize: 14,
    color: '#666',
    marginRight: 5,
  },
  routeId: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#667eea',
  },
  statusBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
  },
  statusText: {
    color: 'white',
    fontSize: 11,
    fontWeight: 'bold',
  },
  pathContainer: {
    marginBottom: 15,
  },
  pathRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  startDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: '#10b981',
    marginRight: 10,
  },
  endDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: '#ef4444',
    marginRight: 10,
  },
  pathLine: {
    width: 2,
    height: 20,
    backgroundColor: '#ddd',
    marginLeft: 5,
    marginVertical: 5,
  },
  locationText: {
    fontSize: 16,
    color: '#333',
    fontWeight: '500',
    flex: 1,
  },
  metricsContainer: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    paddingVertical: 15,
    backgroundColor: '#f8f9fa',
    borderRadius: 12,
    marginBottom: 15,
  },
  metric: {
    alignItems: 'center',
  },
  metricIcon: {
    fontSize: 20,
    marginBottom: 5,
  },
  metricValue: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
  },
  detailsButton: {
    alignItems: 'center',
    paddingVertical: 8,
  },
  detailsButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#667eea',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingTop: 100,
  },
  loadingText: {
    marginTop: 10,
    color: '#666',
    fontSize: 14,
  },
  emptyContainer: {
    alignItems: 'center',
    paddingTop: 80,
  },
  emptyIcon: {
    fontSize: 80,
    marginBottom: 20,
  },
  emptyTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 10,
  },
  emptyText: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
});

export default RoutesTab;