// components/BottomNav.js - Exported Bottom Navigation component (customizable)
import React from 'react';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs'; // Not needed here, just for props
import { BottomTabBar } from '@react-navigation/bottom-tabs';
import { MaterialIcons } from '@expo/vector-icons';

const BottomNav = (props) => {
  return (
    <BottomTabBar
      {...props}
      activeTintColor="#007AFF"
      inactiveTintColor="#666"
      style={{
        position: 'absolute',
        backgroundColor: 'white',
        borderTopWidth: 1,
        borderTopColor: '#eee',
        paddingBottom: 5, // Adjust for safe area if needed
      }}
      labelStyle={{
        fontSize: 12,
        fontWeight: '600',
      }}
    />
  );
};

export default BottomNav;