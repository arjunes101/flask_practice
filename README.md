# Student Registration System

A simple **Flask** web application to manage student records with **MongoDB** as the backend database. Users can **add, view, update, and delete** student details.

---

## Features

* List all students on the home page
* Add a new student
* Update existing student details
* Delete a student with confirmation
* Simple and responsive UI using Bootstrap

---

## Tech Stack

* **Backend:** Python, Flask
* **Database:** MongoDB (via Flask-PyMongo)
* **Frontend:** HTML, Jinja2 templates, Bootstrap 5
* **Environment Variables:** Managed via `.env` file

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd <repo-folder>
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
# Activate venv
# Windows:
venv\Scripts\activate
# Linux / Mac:
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` in the project root. For MongoDB running on this computer, use:

```env
MONGO_URI=mongodb://localhost:27017/studentDB
SECRET_KEY=replace-with-a-random-secret-key
```

Generate a secret key with `python -c "import secrets; print(secrets.token_hex(32))"` and put the result in `.env`. Keep `.env` private; it is ignored by Git. MongoDB must be running locally. If Flask runs in Docker while MongoDB runs on the host, use `mongodb://host.docker.internal:27017/studentDB` instead.

### 5. Run the application

```bash
python app.py
```

Open your browser at: [http://localhost:5000](http://localhost:5000). The `/health` endpoint returns HTTP 200 only when MongoDB responds to a ping.

### Run with Docker

For this Docker command, set `MONGO_URI=mongodb://host.docker.internal:27017/studentDB` in `.env` so the container can reach MongoDB on the host. Build and run the image from the project root:

```bash
docker build -t student-registration .
docker run -d --name student-registration --restart unless-stopped --env-file .env -p 5000:5000 student-registration
```

### Jenkins CI/CD pipeline

The `Jenkinsfile` checks out the repository, installs dependencies, starts a temporary MongoDB container for `pytest`, builds an image tagged with the Git commit SHA, pushes it to ECR, deploys it to EC2, checks `/health`, and emails a success or failure report. Build and Push are separate pipeline stages, and a failing test prevents either stage from running. It polls GitHub every two minutes, so port 8080 does not need to be public.

`Jenkins.Dockerfile` provides Python, Docker CLI, AWS CLI, Git, curl, and the Email Extension plugin. From a checkout of this repository on the EC2 host, build and run Jenkins like this:

```bash
sudo docker build -f Jenkins.Dockerfile -t student-jenkins .
sudo docker volume create jenkins_home
sudo docker run -d --name jenkins --restart unless-stopped --network host \\
  --group-add "$(stat -c '%g' /var/run/docker.sock)" \\
  -v jenkins_home:/var/jenkins_home \\
  -v /var/run/docker.sock:/var/run/docker.sock \\
  student-jenkins --httpPort=8081 --httpListenAddress=127.0.0.1
```

This setup runs Jenkins on the same EC2 instance as the application. The Jenkins container mounts the host Docker socket, so the deployment stage operates the Docker daemon on that EC2 directly; this is the selected deployment connection method and does not require an SSH key inside Jenkins. The Docker socket grants Jenkins jobs control of the EC2 host, so use this setup only for the trusted assignment operator. Keep inbound port 8080 closed and use an SSH tunnel to open Jenkins.

The Jenkins container uses the EC2 instance profile for ECR access. Grant the instance role push and pull access only to the `student-registration` repository. Configure the Jenkins job as **Pipeline script from SCM**, point it at this repository and branch, and use `Jenkinsfile` as the script path.

Create these Jenkins credentials with the exact IDs below:

| Credential ID | Jenkins credential type | Value |
| --- | --- | --- |
| `mongo-uri` | Secret text | MongoDB URI reachable by EC2. A laptop `localhost` URI will not work from EC2; use Atlas or another reachable MongoDB server. |
| `flask-secret-key` | Secret text | A private Flask secret key. |

Configure **Manage Jenkins → System → Extended E-mail Notification** with your mail provider's SMTP host, port, TLS setting, and SMTP credential. Set `EMAIL_TO` in **Manage Jenkins → System → Global properties → Environment variables** to the recipient address. The success message includes the branch, commit SHA, full ECR image tag, EC2 target, and pipeline URL. The failure message includes the failing stage, branch, commit SHA, and a direct console URL. Save the configuration and use Jenkins' test e-mail button before running the pipeline. The app and Jenkins share the EC2 instance, and the app is published on port 5000. Jenkins listens only on `127.0.0.1:8081`; access it through an SSH tunnel, for example `ssh -N -i skyunlocker.pem -L 8082:127.0.0.1:8081 ubuntu@<current-ec2-public-ip>`, then open `http://localhost:8082`.

The EC2 instance needs enough memory to run Jenkins, the temporary MongoDB test container, and the application container together. A `t3.micro` has 1 GiB RAM and may restart Jenkins or fail builds under memory pressure; a `t3.medium` with 4 GiB RAM is recommended for this assignment workload.

### Manual EC2 deployment

If Jenkins is unavailable, SSH to the EC2 host and run the following commands from the instance. Replace `<commit-sha>` with the image tag for the commit you want to deploy. The EC2 instance profile supplies ECR credentials; do not put AWS access keys in these commands.

```bash
REGISTRY=298379897978.dkr.ecr.ap-south-1.amazonaws.com
IMAGE="$REGISTRY/student-registration:<commit-sha>"
aws ecr get-login-password --region ap-south-1 \
  | sudo docker login --username AWS --password-stdin "$REGISTRY"
sudo docker pull "$IMAGE"
sudo docker rm -f student-registration 2>/dev/null || true
sudo --preserve-env=MONGO_URI,SECRET_KEY docker run -d --name student-registration --restart unless-stopped \
  --env MONGO_URI --env SECRET_KEY -p 5000:5000 "$IMAGE"
curl --fail http://127.0.0.1:5000/health
```

Before the first manual deployment, export `MONGO_URI` and `SECRET_KEY` in the SSH shell using values from a secure source. Never commit either value to the repository.

The local `.env`, MongoDB URI, Flask secret, and private SSH key must never be committed. `.env.example` is a safe template; use Jenkins credentials for deployment values.

---

## Project Structure

```
project/
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── add_student.html
│   ├── update_student.html
│
├── app.py
├── Dockerfile
├── Jenkins.Dockerfile
├── Jenkinsfile
├── requirements.txt
├── test_app.py
└── .env.example
```

---

## Screenshots

**Home Page**
Lists all students with Edit/Delete buttons.
- <img width="1902" height="607" alt="image" src="https://github.com/user-attachments/assets/a58a6a6d-4978-4769-8074-232e4d31e69d" />


**Add Student**
Form to add a new student.
- <img width="1897" height="801" alt="image" src="https://github.com/user-attachments/assets/d65d25c3-ebb5-410a-adb1-e130ad7c5878" />


**Update Student**
Form pre-filled with student details.
- <img width="1905" height="897" alt="image" src="https://github.com/user-attachments/assets/04febf01-879f-431f-ab07-abcfb993acf1" />



---

## Notes

* Make sure MongoDB is running and accessible via the URI in `.env`
* Delete action includes a confirmation page to prevent accidental deletion
* Uses `ObjectId` from `bson` to work with MongoDB document IDs
* If you use MongoDB Atlas on macOS, install dependencies again (`pip install -r requirements.txt`). This project now uses `certifi` CA bundle explicitly to avoid common TLS certificate verification failures with `pymongo`.

---

## License

MIT License

---



# flask_practice
