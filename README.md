**Important note:**
This simulator was developed for educational purposes to demonstrate how botnets use IRC channels for command and control (C2). It does not contain or execute commands intended to cause harm or compromise real systems.

<p>&nbsp;</p>

**How it works**
- IRC (Internet Relay Chat) is a text-based communication protocol that allows people to communicate in real time through channels and private messages. Users connect to IRC servers, join chat rooms, and exchange messages with other connected users.
- In botnets, IRC can be used as a Command and Control (C2) system. Infected computers, called bots, connect to an IRC server and join a specific channel where an attacker can send commands. The bots receive these commands and carry out instructions, such as communicating with other infected devices or performing malicious activities. This allows an attacker to manage multiple compromised computers remotely through a centralized communication system.

<p>&nbsp;</p>

**Workflow**
1) The controller sends simulated commands to the IRC server.
2) The IRC server relays messages to the bots.
3) The bots receive and log simulated commands.
