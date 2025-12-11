# codespaces-flask

This project is a Flask web application that provides an interface for managing procurements. It fetches data from an external API and allows users to download procurement details and associated documents.

## Project Structure

- **app.py**: Main application file that sets up the Flask app and defines routes.
- **requirements.txt**: Lists the Python dependencies required for the project.
- **.gitignore**: Specifies files and directories to be ignored by Git.
- **.env.example**: Example environment variables for configuration.
- **Dockerfile**: Instructions for building a Docker image for the application.
- **.devcontainer/**: Contains configuration for the development container.
  - **devcontainer.json**: Configuration settings for the development container.
  - **Dockerfile**: Instructions for building the development container image.
- **templates/**: Contains HTML templates used by Flask.
  - **index.html**: Main page template.
- **static/**: Contains static files such as CSS and JavaScript.
  - **css/**: Directory for CSS files.
    - **style.css**: Styles for the application.
  - **js/**: Directory for JavaScript files.
    - **main.js**: JavaScript code for the application.
- **src/**: Contains source code for fetching data and utility functions.
  - **fetcher.py**: Functions for fetching data from external APIs.
  - **utils.py**: Utility functions used throughout the application.
  - **__init__.py**: Marks the directory as a Python package.
- **tests/**: Contains unit tests for the application.
  - **test_app.py**: Tests for the application functionality.
- **docs/**: Documentation for the project.
  - **architecture.md**: Details the architecture of the application.

## Setup Instructions

1. Clone the repository:
   ```
   git clone <repository-url>
   cd codespaces-flask
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   - Copy `.env.example` to `.env` and update the values as needed.

4. Run the application:
   ```
   python app.py
   ```

5. Access the application at `http://localhost:5000`.

## Usage

- Use the main page to view and manage procurements.
- You can refresh the data from the API and download procurement details in Excel format.
- Documents associated with procurements can be downloaded as a ZIP file.

## Contributing

Contributions are welcome! Please open an issue or submit a pull request for any improvements or bug fixes.