// Enhanced RouteDetailsScreen with Phase 1 Features
// Adds route completion logging with fuel consumption tracking

import React, { useState, useEffect, useRef } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, ActivityIndicator, ScrollView, Alert, TextInput, Modal } from 'react-native';
import MapView, { Marker, Polyline, PROVIDER_GOOGLE } from 'react-native-maps';
import axios from 'axios';
import { API_URL } from '../config';

const RouteDetailsScreen = ({ route, navigation }) => {
    const { routeData } = route.params;
    const [optimizedRoutes, setOptimizedRoutes] = useState([]);
    const [selectedRoute, setSelectedRoute] = useState(null);
    const [loading, setLoading] = useState(false);
    const [showCompleteModal, setShowCompleteModal] = useState(false);
    const [fuelConsumed, setFuelConsumed] = useState('');
    const [startTime, setStartTime] = useState(null);
    const [currentLocation, setCurrentLocation] = useState(null);
    const [simulationActive, setSimulationActive] = useState(false);
    const [simulationPaused, setSimulationPaused] = useState(false);
    const [simulationInterval, setSimulationInterval] = useState(null);

    // Use ref to track pause state for interval callback
    const isPausedRef = useRef(false);
    const stepRef = useRef(0);

    const fetchOptimizedRoutes = async () => {
        setLoading(true);
        try {
            const response = await axios.post(`${API_URL}/api/route-optimize`, {
                route_id: routeData.id
            });

            if (response.data.success && response.data.routes) {
                setOptimizedRoutes(response.data.routes);
                setSelectedRoute(response.data.routes[0]);
            } else {
                Alert.alert('Error', response.data.error || 'Failed to optimize route');
            }
        } catch (error) {
            console.error('Optimization error:', error);
            Alert.alert('Error', 'Failed to fetch optimized routes');
        } finally {
            setLoading(false);
        }
    };

    const startRoute = async () => {
        try {
            await axios.post(`${API_URL}/api/route/start`, {
                route_id: routeData.id,
                distance_km: selectedRoute?.total_distance_km,
                estimated_time_min: selectedRoute?.adjusted_eta_min
            });
            console.log('Route started/updated on server');
        } catch (error) {
            console.error('Error starting route on server:', error);
        }

        setStartTime(new Date());
        Alert.alert('Route Started', 'Good luck with your delivery!');
    };

    const completeRoute = async () => {
        if (!fuelConsumed || parseFloat(fuelConsumed) <= 0) {
            Alert.alert('Error', 'Please enter fuel consumed');
            return;
        }

        if (!startTime) {
            Alert.alert('Error', 'Please start the route first');
            return;
        }

        const endTime = new Date();
        const durationMin = Math.round((endTime - startTime) / 60000);

        try {
            const response = await axios.post(`${API_URL}/api/route/complete`, {
                route_id: routeData.id,
                actual_duration_min: durationMin,
                actual_fuel_consumed: parseFloat(fuelConsumed),
                weather_condition: 'clear', // TODO: Get from weather API
                weather_temperature: 25.0,
                traffic_level: 'moderate',
                start_time: startTime.toISOString(),
                end_time: endTime.toISOString(),
                notes: 'Completed via mobile app'
            });

            if (response.data.success) {
                Alert.alert('Success', 'Route completed and logged!', [
                    { text: 'OK', onPress: () => navigation.goBack() }
                ]);
                setShowCompleteModal(false);
            } else {
                Alert.alert('Error', response.data.error || 'Failed to complete route');
            }
        } catch (error) {
            console.error('Complete route error:', error);
            Alert.alert('Error', 'Failed to complete route');
        }
    };

    // Client-side simulation logic with pause/resume/stop
    const startAppSimulation = async () => {
        if (!selectedRoute || !selectedRoute.route_coordinates) {
            Alert.alert('Error', 'Please optimize route first to get path');
            return;
        }

        // Update server with selected route metrics
        try {
            await axios.post(`${API_URL}/api/route/start`, {
                route_id: routeData.id,
                distance_km: selectedRoute.total_distance_km,
                estimated_time_min: selectedRoute.adjusted_eta_min
            });
        } catch (error) {
            console.error('Error syncing simulation start:', error);
        }

        const coords = selectedRoute.route_coordinates; // [[lat, lon], ...]
        Alert.alert('Simulation', 'Starting simulation...');

        setSimulationActive(true);
        setSimulationPaused(false);
        isPausedRef.current = false;
        stepRef.current = 0;

        const totalSteps = coords.length;

        // Loop through coordinates
        const interval = setInterval(async () => {
            // Check ref value instead of state
            if (isPausedRef.current) {
                console.log('Simulation paused, skipping step');
                return; // Skip this iteration if paused
            }

            // Check if we've reached or passed the end
            if (stepRef.current >= totalSteps - 1) {
                clearInterval(interval);
                setSimulationActive(false);
                setSimulationInterval(null);

                // Show completion dialog with options
                Alert.alert(
                    'Simulation Complete',
                    'You have reached the destination. Would you like to mark this route as completed?',
                    [
                        {
                            text: 'Ignore',
                            onPress: () => {
                                console.log('Simulation completed - ignored');
                                setCurrentLocation(null);
                            },
                            style: 'cancel'
                        },
                        {
                            text: 'Mark as Completed',
                            onPress: () => {
                                setShowCompleteModal(true);
                            }
                        }
                    ],
                    { cancelable: false }
                );
                return;
            }

            const [lat, lon] = coords[stepRef.current];
            setCurrentLocation({ latitude: lat, longitude: lon });

            try {
                // Send update to server
                await axios.post(`${API_URL}/api/gps/update`, {
                    route_id: routeData.id,
                    agent_id: routeData.agent_id,
                    latitude: lat,
                    longitude: lon,
                    speed: 60, // Simulated speed
                    heading: 0 // Simplified
                });
                console.log(`Simulated step ${stepRef.current}/${totalSteps}: ${lat}, ${lon}`);
            } catch (err) {
                console.error("Simulation upload error:", err);
            }

            stepRef.current += 2; // Skip points to speed up
        }, 2000); // 2 seconds delay

        setSimulationInterval(interval);
    };

    const pauseSimulation = () => {
        setSimulationPaused(true);
        isPausedRef.current = true;
        Alert.alert('Simulation Paused', 'Simulation has been paused');
    };

    const resumeSimulation = () => {
        setSimulationPaused(false);
        isPausedRef.current = false;
        Alert.alert('Simulation Resumed', 'Simulation has been resumed');
    };

    const stopSimulation = () => {
        if (simulationInterval) {
            clearInterval(simulationInterval);
            setSimulationInterval(null);
        }
        setSimulationActive(false);
        setSimulationPaused(false);
        setCurrentLocation(null);
        Alert.alert('Simulation Stopped', 'Simulation has been stopped');
    };

    const getMapRegion = () => {
        if (!routeData) return null;

        const startLat = parseFloat(routeData.start_lat);
        const startLon = parseFloat(routeData.start_lon);
        const endLat = parseFloat(routeData.end_lat);
        const endLon = parseFloat(routeData.end_lon);

        const midLat = (startLat + endLat) / 2;
        const midLon = (startLon + endLon) / 2;
        const latDelta = Math.abs(startLat - endLat) * 1.5;
        const lonDelta = Math.abs(startLon - endLon) * 1.5;

        return {
            latitude: midLat,
            longitude: midLon,
            latitudeDelta: Math.max(latDelta, 0.1),
            longitudeDelta: Math.max(lonDelta, 0.1),
        };
    };

    return (
        <View style={styles.container}>
            {/* Map */}
            <MapView
                provider={PROVIDER_GOOGLE}
                style={styles.map}
                initialRegion={getMapRegion()}
            >
                <Marker
                    coordinate={{
                        latitude: parseFloat(routeData.start_lat),
                        longitude: parseFloat(routeData.start_lon),
                    }}
                    title={routeData.start_name}
                    pinColor="green"
                />

                <Marker
                    coordinate={{
                        latitude: parseFloat(routeData.end_lat),
                        longitude: parseFloat(routeData.end_lon),
                    }}
                    title={routeData.end_name}
                    pinColor="red"
                />

                {/* Simulation/Live Marker */}
                {currentLocation && (
                    <Marker
                        coordinate={currentLocation}
                        title="You"
                        anchor={{ x: 0.5, y: 0.5 }}
                    >
                        <View style={styles.vehicleMarker}>
                            <Text style={styles.vehicleIcon}>🚚</Text>
                        </View>
                    </Marker>
                )}

                {selectedRoute && selectedRoute.route_coordinates && (
                    <Polyline
                        coordinates={selectedRoute.route_coordinates.map(coord => ({
                            latitude: coord[0],
                            longitude: coord[1],
                        }))}
                        strokeColor={selectedRoute.route_color || '#007AFF'}
                        strokeWidth={4}
                    />
                )}
            </MapView>

            {/* Bottom Sheet */}
            <View style={styles.bottomSheet}>
                <View style={styles.handle} />

                <ScrollView showsVerticalScrollIndicator={false}>
                    {/* Route Header */}
                    <View style={styles.header}>
                        <Text style={styles.routeTitle}>Route #{routeData.id}</Text>
                        <View style={[styles.statusBadge, { backgroundColor: routeData.status === 'completed' ? '#10b981' : '#f59e0b' }]}>
                            <Text style={styles.statusText}>{routeData.status?.toUpperCase()}</Text>
                        </View>
                    </View>

                    {/* Route Info */}
                    <View style={styles.infoCard}>
                        <View style={styles.infoRow}>
                            <Text style={styles.infoLabel}>From:</Text>
                            <Text style={styles.infoValue}>{routeData.start_name}</Text>
                        </View>
                        <View style={styles.infoRow}>
                            <Text style={styles.infoLabel}>To:</Text>
                            <Text style={styles.infoValue}>{routeData.end_name}</Text>
                        </View>
                    </View>

                    {/* Action Buttons */}
                    {routeData.status !== 'completed' && (
                        <View style={styles.actionButtons}>
                            {!simulationActive ? (
                                <>
                                    {!startTime ? (
                                        <>
                                            <TouchableOpacity
                                                style={[styles.actionButton, styles.startButton]}
                                                onPress={startRoute}
                                            >
                                                <Text style={styles.actionButtonText}>▶️ Start Route</Text>
                                            </TouchableOpacity>

                                            {/* Simulation Button - Only show after optimization */}
                                            {optimizedRoutes.length > 0 && selectedRoute && (
                                                <TouchableOpacity
                                                    style={[styles.actionButton, styles.simulateButton, { marginTop: 10 }]}
                                                    onPress={startAppSimulation}
                                                >
                                                    <Text style={styles.actionButtonText}>🎮 Simulate Route</Text>
                                                </TouchableOpacity>
                                            )}
                                        </>
                                    ) : (
                                        <TouchableOpacity
                                            style={[styles.actionButton, styles.completeButton]}
                                            onPress={() => setShowCompleteModal(true)}
                                        >
                                            <Text style={styles.actionButtonText}>✅ Complete Route</Text>
                                        </TouchableOpacity>
                                    )}
                                </>
                            ) : (
                                /* Simulation Controls */
                                <View style={styles.simulationControls}>
                                    <Text style={styles.simulationStatusText}>
                                        {simulationPaused ? '⏸️ Simulation Paused' : '▶️ Simulation Running'}
                                    </Text>
                                    <View style={styles.controlButtonsRow}>
                                        {!simulationPaused ? (
                                            <TouchableOpacity
                                                style={[styles.controlButton, styles.pauseButton]}
                                                onPress={pauseSimulation}
                                            >
                                                <Text style={styles.controlButtonText}>⏸️ Pause</Text>
                                            </TouchableOpacity>
                                        ) : (
                                            <TouchableOpacity
                                                style={[styles.controlButton, styles.resumeButton]}
                                                onPress={resumeSimulation}
                                            >
                                                <Text style={styles.controlButtonText}>▶️ Resume</Text>
                                            </TouchableOpacity>
                                        )}
                                        <TouchableOpacity
                                            style={[styles.controlButton, styles.stopButton]}
                                            onPress={stopSimulation}
                                        >
                                            <Text style={styles.controlButtonText}>⏹️ Stop</Text>
                                        </TouchableOpacity>
                                    </View>
                                </View>
                            )}
                        </View>
                    )}

                    {/* Optimize Button */}
                    {!loading && optimizedRoutes.length === 0 && (
                        <TouchableOpacity
                            style={styles.optimizeButton}
                            onPress={fetchOptimizedRoutes}
                            activeOpacity={0.8}
                        >
                            <Text style={styles.optimizeButtonText}>🚀 Optimize Route</Text>
                        </TouchableOpacity>
                    )}

                    {/* Loading */}
                    {loading && (
                        <View style={styles.loadingContainer}>
                            <ActivityIndicator size="large" color="#667eea" />
                            <Text style={styles.loadingText}>Calculating optimal routes...</Text>
                        </View>
                    )}

                    {/* Route Options */}
                    {optimizedRoutes.length > 0 && (
                        <View style={styles.routeOptions}>
                            <Text style={styles.sectionTitle}>Available Routes</Text>
                            {optimizedRoutes.map((r, index) => (
                                <TouchableOpacity
                                    key={index}
                                    style={[
                                        styles.routeCard,
                                        selectedRoute === r && styles.routeCardSelected
                                    ]}
                                    onPress={() => setSelectedRoute(r)}
                                    activeOpacity={0.7}
                                >
                                    <View style={styles.routeCardHeader}>
                                        <View style={[styles.routeIndicator, { backgroundColor: r.route_color }]} />
                                        <View style={styles.routeCardInfo}>
                                            <Text style={styles.routeName}>{r.route_name}</Text>
                                            <Text style={styles.routeDescription}>{r.route_description}</Text>
                                        </View>
                                        {r.is_recommended && (
                                            <View style={styles.recommendedBadge}>
                                                <Text style={styles.recommendedText}>⭐ Best</Text>
                                            </View>
                                        )}
                                    </View>

                                    <View style={styles.routeMetrics}>
                                        <View style={styles.metric}>
                                            <Text style={styles.metricValue}>{r.total_distance_km} km</Text>
                                            <Text style={styles.metricLabel}>Distance</Text>
                                        </View>
                                        <View style={styles.metric}>
                                            <Text style={styles.metricValue}>{r.adjusted_eta_min} min</Text>
                                            <Text style={styles.metricLabel}>ETA</Text>
                                        </View>
                                        <View style={styles.metric}>
                                            <Text style={styles.metricValue}>{(r.road_score * 100).toFixed(0)}%</Text>
                                            <Text style={styles.metricLabel}>Safety</Text>
                                        </View>
                                    </View>
                                </TouchableOpacity>
                            ))}
                        </View>
                    )}
                </ScrollView>
            </View>

            {/* Complete Route Modal */}
            <Modal
                visible={showCompleteModal}
                transparent={true}
                animationType="slide"
            >
                <View style={styles.modalOverlay}>
                    <View style={styles.modalContent}>
                        <Text style={styles.modalTitle}>Complete Route</Text>

                        <Text style={styles.modalLabel}>Fuel Consumed (liters):</Text>
                        <TextInput
                            style={styles.modalInput}
                            placeholder="Enter fuel consumed"
                            keyboardType="decimal-pad"
                            value={fuelConsumed}
                            onChangeText={setFuelConsumed}
                        />

                        <View style={styles.modalButtons}>
                            <TouchableOpacity
                                style={[styles.modalButton, styles.cancelButton]}
                                onPress={() => setShowCompleteModal(false)}
                            >
                                <Text style={styles.cancelButtonText}>Cancel</Text>
                            </TouchableOpacity>
                            <TouchableOpacity
                                style={[styles.modalButton, styles.submitButton]}
                                onPress={completeRoute}
                            >
                                <Text style={styles.submitButtonText}>Submit</Text>
                            </TouchableOpacity>
                        </View>
                    </View>
                </View>
            </Modal>
        </View>
    );
};

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#f5f5f5',
    },
    map: {
        flex: 1,
    },
    bottomSheet: {
        position: 'absolute',
        bottom: 0,
        left: 0,
        right: 0,
        backgroundColor: 'white',
        borderTopLeftRadius: 25,
        borderTopRightRadius: 25,
        paddingHorizontal: 20,
        paddingBottom: 20,
        maxHeight: '60%',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: -3 },
        shadowOpacity: 0.1,
        shadowRadius: 10,
        elevation: 10,
    },
    handle: {
        width: 40,
        height: 5,
        backgroundColor: '#ddd',
        borderRadius: 3,
        alignSelf: 'center',
        marginVertical: 10,
    },
    header: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: 15,
    },
    routeTitle: {
        fontSize: 24,
        fontWeight: 'bold',
        color: '#333',
    },
    statusBadge: {
        paddingHorizontal: 12,
        paddingVertical: 6,
        borderRadius: 20,
    },
    statusText: {
        color: 'white',
        fontSize: 12,
        fontWeight: 'bold',
    },
    infoCard: {
        backgroundColor: '#f8f9fa',
        borderRadius: 12,
        padding: 15,
        marginBottom: 15,
    },
    infoRow: {
        flexDirection: 'row',
        marginBottom: 8,
    },
    infoLabel: {
        fontSize: 14,
        color: '#666',
        width: 60,
    },
    infoValue: {
        fontSize: 14,
        color: '#333',
        fontWeight: '600',
        flex: 1,
    },
    actionButtons: {
        marginBottom: 15,
    },
    actionButton: {
        borderRadius: 12,
        padding: 16,
        alignItems: 'center',
    },
    startButton: {
        backgroundColor: '#10b981',
    },
    simulateButton: {
        backgroundColor: '#8b5cf6', // Violet color
    },
    completeButton: {
        backgroundColor: '#667eea',
    },
    actionButtonText: {
        color: 'white',
        fontSize: 16,
        fontWeight: 'bold',
    },
    optimizeButton: {
        backgroundColor: '#667eea',
        borderRadius: 12,
        padding: 16,
        alignItems: 'center',
        marginBottom: 15,
        shadowColor: '#667eea',
        shadowOffset: { width: 0, height: 4 },
        shadowOpacity: 0.3,
        shadowRadius: 8,
        elevation: 5,
    },
    optimizeButtonText: {
        color: 'white',
        fontSize: 16,
        fontWeight: 'bold',
    },
    loadingContainer: {
        padding: 30,
        alignItems: 'center',
    },
    loadingText: {
        marginTop: 10,
        color: '#666',
        fontSize: 14,
    },
    routeOptions: {
        marginBottom: 20,
    },
    sectionTitle: {
        fontSize: 18,
        fontWeight: 'bold',
        color: '#333',
        marginBottom: 12,
    },
    routeCard: {
        backgroundColor: 'white',
        borderRadius: 12,
        padding: 15,
        marginBottom: 12,
        borderWidth: 2,
        borderColor: '#e5e5e5',
    },
    routeCardSelected: {
        borderColor: '#667eea',
        backgroundColor: '#f0f4ff',
    },
    routeCardHeader: {
        flexDirection: 'row',
        alignItems: 'center',
        marginBottom: 12,
    },
    routeIndicator: {
        width: 4,
        height: 40,
        borderRadius: 2,
        marginRight: 12,
    },
    routeCardInfo: {
        flex: 1,
    },
    routeName: {
        fontSize: 16,
        fontWeight: 'bold',
        color: '#333',
    },
    routeDescription: {
        fontSize: 12,
        color: '#666',
        marginTop: 2,
    },
    recommendedBadge: {
        backgroundColor: '#fef3c7',
        paddingHorizontal: 10,
        paddingVertical: 4,
        borderRadius: 12,
    },
    recommendedText: {
        fontSize: 12,
        fontWeight: 'bold',
        color: '#92400e',
    },
    routeMetrics: {
        flexDirection: 'row',
        justifyContent: 'space-around',
        paddingTop: 12,
        borderTopWidth: 1,
        borderTopColor: '#e5e5e5',
    },
    metric: {
        alignItems: 'center',
    },
    metricValue: {
        fontSize: 18,
        fontWeight: 'bold',
        color: '#667eea',
    },
    metricLabel: {
        fontSize: 12,
        color: '#666',
        marginTop: 2,
    },
    modalOverlay: {
        flex: 1,
        backgroundColor: 'rgba(0,0,0,0.5)',
        justifyContent: 'center',
        alignItems: 'center',
    },
    modalContent: {
        backgroundColor: 'white',
        borderRadius: 20,
        padding: 25,
        width: '85%',
    },
    modalTitle: {
        fontSize: 22,
        fontWeight: 'bold',
        color: '#333',
        marginBottom: 20,
        textAlign: 'center',
    },
    modalLabel: {
        fontSize: 14,
        color: '#666',
        marginBottom: 8,
        fontWeight: '600',
    },
    modalInput: {
        backgroundColor: '#f5f5f5',
        borderRadius: 12,
        padding: 15,
        fontSize: 16,
        marginBottom: 20,
    },
    modalButtons: {
        flexDirection: 'row',
        justifyContent: 'space-between',
    },
    modalButton: {
        flex: 1,
        padding: 15,
        borderRadius: 12,
        alignItems: 'center',
        marginHorizontal: 5,
    },
    cancelButton: {
        backgroundColor: '#f5f5f5',
    },
    submitButton: {
        backgroundColor: '#667eea',
    },
    cancelButtonText: {
        color: '#666',
        fontSize: 16,
        fontWeight: 'bold',
    },
    submitButtonText: {
        color: 'white',
        fontSize: 16,
        fontWeight: 'bold',
    },
    vehicleMarker: {
        backgroundColor: 'white',
        padding: 5,
        borderRadius: 20,
        borderWidth: 2,
        borderColor: '#4CAF50',
        elevation: 5,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.25,
        shadowRadius: 3.84,
    },
    vehicleIcon: {
        fontSize: 20,
    },
    simulationControls: {
        backgroundColor: '#f8f9fa',
        borderRadius: 12,
        padding: 15,
        marginBottom: 15,
    },
    simulationStatusText: {
        fontSize: 16,
        fontWeight: 'bold',
        color: '#333',
        textAlign: 'center',
        marginBottom: 15,
    },
    controlButtonsRow: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        gap: 10,
    },
    controlButton: {
        flex: 1,
        borderRadius: 12,
        padding: 14,
        alignItems: 'center',
    },
    pauseButton: {
        backgroundColor: '#FFA500',
    },
    resumeButton: {
        backgroundColor: '#10b981',
    },
    stopButton: {
        backgroundColor: '#ef4444',
    },
    controlButtonText: {
        color: 'white',
        fontSize: 14,
        fontWeight: 'bold',
    },
});

export default RouteDetailsScreen;
