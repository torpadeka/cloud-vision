## ADDED Requirements

### Requirement: Choose the AI in the app
The system SHALL have a settings page where the user picks the AI: off, OpenRouter, a model on this PC, or any other service with an OpenAI-style address. It SHALL fill in known addresses and ask for a key only where one is needed.

#### Scenario: OpenRouter
- **WHEN** the user picks OpenRouter and enters a key
- **THEN** the address is filled in, and the user can choose a model

#### Scenario: Model on this PC
- **WHEN** the user picks Ollama or LM Studio
- **THEN** the local address is filled in, no key is asked for, and the page says that nothing leaves the PC

#### Scenario: Off
- **WHEN** the user picks "off"
- **THEN** every page shows its version without AI

### Requirement: List models that fit
For OpenRouter, the system SHALL list the models that can answer in a fixed shape and are offered without storage, with their prices. The user can also type a model name.

#### Scenario: Model without a zero-storage offer
- **WHEN** the user types a model that is only offered with storage
- **THEN** the page says so and doesn't save it

### Requirement: Test the connection
The system SHALL offer a test that sends made-up facts and shows if the answer passed the checks, how long it took, and the cost if the service reports it.

#### Scenario: It works
- **WHEN** the test answer passes the checks
- **THEN** the page says how many lines passed and how long it took

#### Scenario: Wrong key
- **WHEN** the service rejects the key
- **THEN** the page says that the key was not accepted, without showing the key

#### Scenario: Model can't keep the shape
- **WHEN** the answer doesn't fit the shape twice in a row
- **THEN** the page says that this model doesn't suit the app and suggests picking another

### Requirement: Set it up with a file
The system SHALL read `CLOUDVISION_AI_URL`, `CLOUDVISION_AI_MODEL` and `CLOUDVISION_AI_KEY` from `.env` when it starts. Settings saved in the app win over the file, and the page MUST show which of the two is in use.

#### Scenario: Only the file
- **WHEN** `.env` has all three values and nothing was saved in the app
- **THEN** AI text works, and the settings page says "from .env"

#### Scenario: Both
- **WHEN** the user saves another model in the app
- **THEN** the app uses that model, and `.env` stays as it is

### Requirement: Protect the key
A key saved in the app MUST be stored outside the project and MUST NOT be sent back to the page. A key belongs to one address, so a new address MUST remove the saved key. The server MUST accept changes only from the app's own page. Addresses MUST use https unless they are on this PC.

#### Scenario: Open the settings again
- **WHEN** a key is saved and the page is opened again
- **THEN** only the last four characters are shown

#### Scenario: New address
- **WHEN** the user changes the address to another service
- **THEN** the old key is removed and never sent to the new address

#### Scenario: Another website
- **WHEN** a website open in the same browser tries to change the settings
- **THEN** the server rejects it

### Requirement: No storage and no training
Every request to OpenRouter MUST ask for providers that don't store or train on it. If none is available, the system MUST NOT send the request.

#### Scenario: No provider fits
- **WHEN** no provider of the chosen model meets both conditions
- **THEN** the page says so and shows the version without AI

#### Scenario: Another service
- **WHEN** the user enters an address the app doesn't know
- **THEN** the page reminds them to check that the service doesn't store or train on requests, because the match data license asks for it

### Requirement: Hidden without a server
The settings page MUST NOT appear when the app runs as plain files.

#### Scenario: Public demo
- **WHEN** a judge opens the hosted demo
- **THEN** there is no field for a key, and AI text is the saved text
