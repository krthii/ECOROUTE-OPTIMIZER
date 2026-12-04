// EcoRoute Optimizer - Chatbot Component for Expo App
import React, { useState, useEffect, useRef } from 'react';
import {
    View,
    Text,
    TextInput,
    TouchableOpacity,
    FlatList,
    StyleSheet,
    KeyboardAvoidingView,
    Platform,
    ActivityIndicator,
} from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { API_URL } from '../config';

export default function ChatbotScreen() {
    const [agentId, setAgentId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [inputText, setInputText] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [suggestions, setSuggestions] = useState([]);
    const flatListRef = useRef(null);

    useEffect(() => {
        loadUserAndData();
    }, []);

    const loadUserAndData = async () => {
        try {
            // Get user_id from AsyncStorage (stored during login)
            const userId = await AsyncStorage.getItem('user_id');
            if (userId) {
                setAgentId(parseInt(userId));
                loadChatHistory(parseInt(userId));
                loadSuggestions(parseInt(userId));
            }
        } catch (error) {
            console.error('Error loading user:', error);
        }
    };

    const loadChatHistory = async (currentAgentId) => {
        if (!currentAgentId) return;

        try {
            const response = await fetch(`${API_URL}/api/chatbot/history/${currentAgentId}`);
            const data = await response.json();

            if (data.success) {
                const formattedMessages = [];
                data.history.forEach((msg) => {
                    formattedMessages.push({
                        id: `user_${msg.id}`,
                        text: msg.user_message,
                        isUser: true,
                        timestamp: msg.created_at,
                    });
                    formattedMessages.push({
                        id: `bot_${msg.id}`,
                        text: msg.bot_response,
                        isUser: false,
                        timestamp: msg.created_at,
                    });
                });

                setMessages(formattedMessages);
            }
        } catch (error) {
            console.error('Error loading chat history:', error);
        }
    };

    const loadSuggestions = async (currentAgentId) => {
        if (!currentAgentId) return;

        try {
            const response = await fetch(`${API_URL}/api/chatbot/suggestions/${currentAgentId}`);
            const data = await response.json();

            if (data.success) {
                setSuggestions(data.suggestions);
            }
        } catch (error) {
            console.error('Error loading suggestions:', error);
        }
    };

    const sendMessage = async (text) => {
        if (!text.trim() || !agentId) return;

        const userMessage = {
            id: Date.now().toString(),
            text: text.trim(),
            isUser: true,
            timestamp: new Date().toISOString(),
        };

        setMessages((prev) => [...prev, userMessage]);
        setInputText('');
        setIsLoading(true);

        try {
            const response = await fetch(`${API_URL}/api/chatbot/message`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    agent_id: agentId,
                    message: text.trim(),
                }),
            });

            const data = await response.json();

            if (data.success) {
                const botMessage = {
                    id: `bot_${Date.now()}`,
                    text: data.response,
                    isUser: false,
                    timestamp: new Date().toISOString(),
                    intent: data.intent,
                };

                setMessages((prev) => [...prev, botMessage]);
            } else {
                throw new Error(data.error || 'Failed to get response');
            }
        } catch (error) {
            console.error('Error sending message:', error);

            const errorMessage = {
                id: `error_${Date.now()}`,
                text: 'Sorry, I encountered an error. Please try again.',
                isUser: false,
                timestamp: new Date().toISOString(),
            };

            setMessages((prev) => [...prev, errorMessage]);
        } finally {
            setIsLoading(false);
        }
    };

    const renderMessage = ({ item }) => (
        <View
            style={[
                styles.messageBubble,
                item.isUser ? styles.userBubble : styles.botBubble,
            ]}
        >
            <Text style={[
                styles.messageText,
                item.isUser ? styles.userText : styles.botText,
            ]}>
                {item.text}
            </Text>
            <Text style={styles.timestamp}>
                {new Date(item.timestamp).toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit'
                })}
            </Text>
        </View>
    );

    const renderSuggestion = (suggestion, index) => (
        <TouchableOpacity
            key={index}
            style={styles.suggestionChip}
            onPress={() => sendMessage(suggestion)}
        >
            <Text style={styles.suggestionText}>{suggestion}</Text>
        </TouchableOpacity>
    );

    if (!agentId) {
        return (
            <View style={styles.loadingContainer}>
                <ActivityIndicator size="large" color="#007AFF" />
                <Text style={styles.loadingText}>Loading...</Text>
            </View>
        );
    }

    return (
        <KeyboardAvoidingView
            style={styles.container}
            behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
            keyboardVerticalOffset={90}
        >
            <View style={styles.header}>
                <Text style={styles.headerTitle}>Delivery Assistant</Text>
                <Text style={styles.headerSubtitle}>Ask me anything!</Text>
            </View>

            {messages.length === 0 && (
                <View style={styles.suggestionsContainer}>
                    <Text style={styles.suggestionsTitle}>Try asking:</Text>
                    <View style={styles.suggestionsRow}>
                        {suggestions.map(renderSuggestion)}
                    </View>
                </View>
            )}

            <FlatList
                ref={flatListRef}
                data={messages}
                renderItem={renderMessage}
                keyExtractor={(item) => item.id}
                contentContainerStyle={styles.messagesList}
                onContentSizeChange={() => flatListRef.current?.scrollToEnd()}
                onLayout={() => flatListRef.current?.scrollToEnd()}
            />

            {isLoading && (
                <View style={styles.loadingContainer}>
                    <ActivityIndicator size="small" color="#007AFF" />
                    <Text style={styles.loadingText}>Thinking...</Text>
                </View>
            )}

            <View style={styles.inputContainer}>
                <TextInput
                    style={styles.input}
                    value={inputText}
                    onChangeText={setInputText}
                    placeholder="Type your message..."
                    placeholderTextColor="#999"
                    multiline
                    maxLength={500}
                    onSubmitEditing={() => sendMessage(inputText)}
                />
                <TouchableOpacity
                    style={[styles.sendButton, !inputText.trim() && styles.sendButtonDisabled]}
                    onPress={() => sendMessage(inputText)}
                    disabled={!inputText.trim() || isLoading}
                >
                    <Text style={styles.sendButtonText}>Send</Text>
                </TouchableOpacity>
            </View>
        </KeyboardAvoidingView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#F5F5F5',
    },
    loadingContainer: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
        backgroundColor: '#F5F5F5',
    },
    loadingText: {
        marginTop: 10,
        color: '#666',
        fontSize: 14,
    },
    header: {
        backgroundColor: '#007AFF',
        padding: 16,
        paddingTop: 50,
        borderBottomLeftRadius: 20,
        borderBottomRightRadius: 20,
    },
    headerTitle: {
        fontSize: 24,
        fontWeight: 'bold',
        color: '#FFF',
    },
    headerSubtitle: {
        fontSize: 14,
        color: '#E0E0E0',
        marginTop: 4,
    },
    suggestionsContainer: {
        padding: 16,
    },
    suggestionsTitle: {
        fontSize: 16,
        fontWeight: '600',
        color: '#333',
        marginBottom: 12,
    },
    suggestionsRow: {
        flexDirection: 'row',
        flexWrap: 'wrap',
        gap: 8,
    },
    suggestionChip: {
        backgroundColor: '#FFF',
        paddingHorizontal: 16,
        paddingVertical: 10,
        borderRadius: 20,
        borderWidth: 1,
        borderColor: '#007AFF',
        marginBottom: 8,
    },
    suggestionText: {
        color: '#007AFF',
        fontSize: 14,
    },
    messagesList: {
        padding: 16,
        flexGrow: 1,
    },
    messageBubble: {
        maxWidth: '80%',
        padding: 12,
        borderRadius: 16,
        marginBottom: 12,
    },
    userBubble: {
        alignSelf: 'flex-end',
        backgroundColor: '#007AFF',
    },
    botBubble: {
        alignSelf: 'flex-start',
        backgroundColor: '#FFF',
        borderWidth: 1,
        borderColor: '#E0E0E0',
    },
    messageText: {
        fontSize: 16,
        lineHeight: 22,
    },
    userText: {
        color: '#FFF',
    },
    botText: {
        color: '#333',
    },
    timestamp: {
        fontSize: 11,
        color: '#999',
        marginTop: 4,
        alignSelf: 'flex-end',
    },
    inputContainer: {
        flexDirection: 'row',
        padding: 12,
        backgroundColor: '#FFF',
        borderTopWidth: 1,
        borderTopColor: '#E0E0E0',
        alignItems: 'flex-end',
    },
    input: {
        flex: 1,
        backgroundColor: '#F5F5F5',
        borderRadius: 20,
        paddingHorizontal: 16,
        paddingVertical: 10,
        marginRight: 8,
        maxHeight: 100,
        fontSize: 16,
    },
    sendButton: {
        backgroundColor: '#007AFF',
        paddingHorizontal: 20,
        paddingVertical: 10,
        borderRadius: 20,
        justifyContent: 'center',
    },
    sendButtonDisabled: {
        backgroundColor: '#CCC',
    },
    sendButtonText: {
        color: '#FFF',
        fontSize: 16,
        fontWeight: '600',
    },
});
