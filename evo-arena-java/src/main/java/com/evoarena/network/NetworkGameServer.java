package com.evoarena.network;

import java.io.*;
import java.net.*;
import java.util.*;

/**
 * TCP game server. Hosts a single game session and waits for one client.
 */
public class NetworkGameServer {
    private final String host;
    private int port;
    private ServerSocket serverSocket;
    private Socket clientSocket;
    private String sessionId;
    private volatile boolean running = false;
    
    public NetworkGameServer(String host, int port) {
        this.host = host != null ? host : "0.0.0.0";
        this.port = port;
        this.sessionId = UUID.randomUUID().toString();
    }
    
    public void start() throws IOException {
        serverSocket = new ServerSocket();
        serverSocket.setReuseAddress(true);
        serverSocket.bind(new InetSocketAddress(host, port));
        this.port = serverSocket.getLocalPort();
        running = true;
        System.out.println("Server started on " + host + ":" + this.port);
        System.out.println("Session ID: " + sessionId);
    }
    
    public void waitForClient() throws IOException {
        System.out.println("Waiting for client connection...");
        clientSocket = serverSocket.accept();
        System.out.println("Client connected from " + clientSocket.getInetAddress());
    }
    
    public void sendMessage(Map<String, Object> message) throws IOException {
        if (clientSocket != null && !clientSocket.isClosed()) {
            MessageFraming.sendFramed(clientSocket, message);
        }
    }
    
    public Map<String, Object> receiveMessage() throws IOException {
        if (clientSocket != null && !clientSocket.isClosed()) {
            return MessageFraming.receiveFramed(clientSocket);
        }
        return null;
    }
    
    public void close() {
        running = false;
        try {
            if (clientSocket != null) {
                clientSocket.close();
            }
        } catch (IOException e) {
            // ignore
        }
        try {
            if (serverSocket != null) {
                serverSocket.close();
            }
        } catch (IOException e) {
            // ignore
        }
    }
    
    public String getHost() {
        return host;
    }
    
    public int getPort() {
        return port;
    }
    
    public String getSessionId() {
        return sessionId;
    }
    
    public boolean isRunning() {
        return running;
    }
}