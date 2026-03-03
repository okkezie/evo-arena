package com.evoarena.network;

import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.util.*;

/**
 * Helpers: length-prefixed framing for reliable TCP message delivery.
 * Each message is sent as: [4-byte big-endian length][JSON payload bytes]
 */
public class MessageFraming {
    
    private static final ObjectMapper mapper = new ObjectMapper();
    
    /**
     * Send a JSON message with a 4-byte length prefix.
     */
    public static void sendFramed(Socket socket, Map<String, Object> message) throws IOException {
        byte[] data = mapper.writeValueAsBytes(message);
        byte[] header = ByteBuffer.allocate(4).putInt(data.length).array();
        
        OutputStream out = socket.getOutputStream();
        out.write(header);
        out.write(data);
        out.flush();
    }
    
    /**
     * Receive exactly n bytes from socket.
     */
    private static byte[] recvExact(Socket socket, int n) throws IOException {
        byte[] buf = new byte[n];
        int totalRead = 0;
        InputStream in = socket.getInputStream();
        
        while (totalRead < n) {
            int read = in.read(buf, totalRead, n - totalRead);
            if (read == -1) {
                throw new IOException("Connection closed while receiving data");
            }
            totalRead += read;
        }
        return buf;
    }
    
    /**
     * Receive a length-prefixed JSON message. Returns null on clean disconnect.
     */
    @SuppressWarnings("unchecked")
    public static Map<String, Object> receiveFramed(Socket socket) throws IOException {
        try {
            byte[] header = recvExact(socket, 4);
            int length = ByteBuffer.wrap(header).getInt();
            
            if (length > 10 * 1024 * 1024) {  // Max 10MB
                throw new IOException("Message too large: " + length);
            }
            
            byte[] data = recvExact(socket, length);
            return mapper.readValue(data, Map.class);
        } catch (IOException e) {
            if (e.getMessage().contains("Connection closed")) {
                return null;
            }
            throw e;
        }
    }
}