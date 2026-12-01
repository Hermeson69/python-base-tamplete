### Black Amber Python version

#### Base infra fro this project

![Arquitetura da aplicação](doc/Diagrama%20sem%20nome.drawio(2).png)

##### It is a basic back-end architecture capable of supporting dozens of users simultaneously.

### Client - base web or mobile application
### S3/S2 - Storage of images and videos
### CDN/Middleware - Content delivery network and middleware for caching and load balancing
### Nginx - Web server and reverse proxy for handling requests
### API - Application programming interface for communication between the client and server
### REDIS - In-memory data structure store for caching and session management
### PostgreSQL - Relational database management system for storing structured data
### POSTGRESQL - Relational database management system for storing structured data only from read
### RabbitMQ - Message broker for asynchronous communication between services
### Worker - Background worker for processing tasks asynchronously
### Mail service - Service for sending emails and notifications