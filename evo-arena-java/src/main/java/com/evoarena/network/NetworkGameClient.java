package com.evoarena.network;

import java.io.*;
import java.net.*;
import java.util.*;

/**
 * TCP game client. Connects to a NetworkGameServer.
 */
public class NetworkGameClient {
    private Socket clientSocket;
    private boolean connected = false;
    
    public void connect(String host, int port) throws IOException {
        clientSocket = new Socket();
        clientSocket.connect(new InetSocketAddress(host, port), 10000);
        connected = true;
        System.out.println("Connected to server at " + host + ":" + port);
    }
    
    public void sendMessage(Map<String, Object> message) throws IOException {
        if (connected && clientSocket != null && !clientSocket.isClosed()) {
            MessageFraming.sendFramed(clientSocket, message);
        }
    }
    
    public Map<String, Object> receiveMessage() throws IOException {
        if (connected && clientSocket != null && !clientSocket.isClosed()) {
            return MessageFraming.receiveFramed(clientSocket);
        }
        return null;
    }
    
    public void close() {
        connected = false;
        try {
            if (clientSocket != null) {
                clientSocket.close();
            }
        } catch (IOException e) {
            // ignore
        }
    }
    
    public boolean isConnected() {
        return connected && clientSocket != null && clientSocket.isConnected() && !clientSocket.isClosed();
    }
}