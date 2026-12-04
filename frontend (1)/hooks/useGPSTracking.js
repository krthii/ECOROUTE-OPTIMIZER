// EcoRoute Optimizer - GPS Tracking Hook for Expo App
// Place this in: courier-expo/hooks/useGPSTracking.js

import { useState, useEffect, useRef } from 'react';
import * as Location from 'expo-location';
import { API_URL } from '../config';

export const useGPSTracking = (routeId, agentId, isActive = false) => {
    const [location, setLocation] = useState(null);
    const [error, setError] = useState(null);
    const [isTracking, setIsTracking] = useState(false);
    const locationSubscription = useRef(null);

    useEffect(() => {
        if (isActive && routeId && agentId) {
            startTracking();
        } else {
            stopTracking();
        }

        return () => {
            stopTracking();
        };
    }, [isActive, routeId, agentId]);

    const startTracking = async () => {
        try {
            // Request location permissions
            const { status } = await Location.requestForegroundPermissionsAsync();

            if (status !== 'granted') {
                setError('Location permission denied');
                return;
            }

            console.log('📍 Starting GPS tracking for route', routeId);
            setIsTracking(true);

            // Start watching location with high accuracy
            locationSubscription.current = await Location.watchPositionAsync(
                {
                    accuracy: Location.Accuracy.High,
                    timeInterval: 5000, // Update every 5 seconds
                    distanceInterval: 10, // Or every 10 meters
                },
                async (newLocation) => {
                    const { latitude, longitude, speed, heading, accuracy } = newLocation.coords;

                    setLocation(newLocation);

                    // Send to backend
                    try {
                        const response = await fetch(`${API_URL}/api/gps/update`, {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                            },
                            body: JSON.stringify({
                                route_id: routeId,
                                agent_id: agentId,
                                latitude,
                                longitude,
                                speed: speed || null,
                                heading: heading || null,
                                accuracy: accuracy || null,
                            }),
                        });

                        const data = await response.json();

                        if (!data.success) {
                            console.error('Failed to update GPS:', data.error);
                        }
                    } catch (err) {
                        console.error('Error sending GPS update:', err);
                    }
                }
            );
        } catch (err) {
            console.error('Error starting GPS tracking:', err);
            setError(err.message);
            setIsTracking(false);
        }
    };

    const stopTracking = () => {
        if (locationSubscription.current) {
            locationSubscription.current.remove();
            locationSubscription.current = null;
            setIsTracking(false);
            console.log('⏹️  Stopped GPS tracking');
        }
    };

    const getCurrentLocation = async () => {
        try {
            const currentLocation = await Location.getCurrentPositionAsync({
                accuracy: Location.Accuracy.High,
            });
            setLocation(currentLocation);
            return currentLocation;
        } catch (err) {
            console.error('Error getting current location:', err);
            setError(err.message);
            return null;
        }
    };

    return {
        location,
        isTracking,
        error,
        startTracking,
        stopTracking,
        getCurrentLocation,
    };
};
