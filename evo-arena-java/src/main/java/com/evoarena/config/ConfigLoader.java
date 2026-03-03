package com.evoarena.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.yaml.snakeyaml.Yaml;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Map;

/**
 * Loads configuration from JSON or YAML files.
 */
public class ConfigLoader {
    
    private final ObjectMapper objectMapper;
    private final Yaml yaml;
    
    public ConfigLoader() {
        this.objectMapper = new ObjectMapper();
        this.yaml = new Yaml();
    }
    
    /**
     * Load configuration from a file path.
     * Supports .json and .yaml/.yml extensions.
     */
    public AppConfig loadConfig(String filePath) throws IOException {
        File file = new File(filePath);
        if (!file.exists()) {
            throw new IOException("Config file not found: " + filePath);
        }
        
        String extension = getExtension(filePath).toLowerCase();
        
        try (InputStream is = new FileInputStream(file)) {
            switch (extension) {
                case "json":
                    return objectMapper.readValue(is, AppConfig.class);
                case "yaml":
                case "yml":
                    Map<String, Object> yamlMap = yaml.load(is);
                    return objectMapper.convertValue(yamlMap, AppConfig.class);
                default:
                    throw new IOException("Unsupported config format: " + extension);
            }
        }
    }
    
    /**
     * Load configuration from classpath resource.
     */
    public AppConfig loadConfigFromResource(String resourcePath) throws IOException {
        try (InputStream is = getClass().getClassLoader().getResourceAsStream(resourcePath)) {
            if (is == null) {
                throw new IOException("Resource not found: " + resourcePath);
            }
            return objectMapper.readValue(is, AppConfig.class);
        }
    }
    
    private String getExtension(String filePath) {
        int lastDot = filePath.lastIndexOf('.');
        if (lastDot == -1 || lastDot == filePath.length() - 1) {
            return "";
        }
        return filePath.substring(lastDot + 1);
    }
}