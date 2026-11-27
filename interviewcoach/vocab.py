"""Canonical skill vocabulary: (canonical, category, aliases)."""
from __future__ import annotations
import re

_RAW = [
 # languages
 ("Python","Languages",["Python","Python3"]), ("Java","Languages",["Java","Core Java","Java 17","Java SE"]),
 ("JavaScript","Languages",["JavaScript","JS","ES6"]), ("TypeScript","Languages",["TypeScript"]),
 ("C","Languages",[]), ("C++","Languages",["C++","CPP"]), ("C#","Languages",["C#"]),
 ("SQL","Languages",["SQL","T-SQL","PL/SQL"]), ("MATLAB","Languages",["MATLAB"]),
 ("Bash","Languages",["Bash","Shell scripting","Shell"]), ("Go","Languages",["Golang"]),
 ("Kotlin","Languages",["Kotlin"]), ("HTML/CSS","Languages",["HTML","CSS","HTML5","CSS3"]),
 # frontend
 ("React","Frontend",["React","React.js","ReactJS"]), ("Next.js","Frontend",["Next.js","NextJS","Next"]),
 ("Vue.js","Frontend",["Vue.js","Vue","VueJS"]), ("Angular","Frontend",["Angular","AngularJS"]),
 ("React Native","Frontend",["React Native"]), ("Tailwind CSS","Frontend",["Tailwind","Tailwind CSS"]),
 ("Redux","Frontend",["Redux"]),
 # backend
 ("Node.js","Backend",["Node.js","NodeJS","Node"]), ("Express.js","Backend",["Express.js","Express","ExpressJS"]),
 ("Spring Boot","Backend",["Spring Boot","SpringBoot","Spring Framework","Spring MVC","Spring"]),
 ("FastAPI","Backend",["FastAPI"]), ("Flask","Backend",["Flask"]), ("Django","Backend",["Django"]),
 ("REST APIs","Backend",["REST","RESTful","REST API","REST APIs","RESTful APIs","API development","web services"]),
 ("GraphQL","Backend",["GraphQL"]), ("Microservices","Backend",["Microservices","Microservice"]),
 ("WebSockets","Backend",["WebSocket","WebSockets","Socket.IO","STOMP"]),
 ("JWT","Backend",["JWT","JSON Web Token","JSON Web Tokens"]),
 ("OAuth","Backend",["OAuth","OAuth2","OAuth 2.0","SSO"]),
 ("Hibernate/JPA","Backend",["Hibernate","JPA","Spring Data JPA"]), ("Prisma","Backend",["Prisma"]),
 ("Authentication","Backend",["Authentication","Authorization","Authn","Authz"]),
 ("Caching","Backend",["Caching","Cache"]),
 # databases
 ("PostgreSQL","Databases",["PostgreSQL","Postgres"]), ("MySQL","Databases",["MySQL"]),
 ("MongoDB","Databases",["MongoDB","Mongo"]), ("Redis","Databases",["Redis"]),
 ("NoSQL","Databases",["NoSQL"]), ("Oracle","Databases",["Oracle DB","Oracle Database"]),
 ("SQL Server","Databases",["SQL Server","MSSQL"]), ("Databases","Databases",["RDBMS","relational databases","database design"]),
 # cloud / devops
 ("AWS","Cloud & DevOps",["AWS","Amazon Web Services"]), ("Azure","Cloud & DevOps",["Azure"]),
 ("GCP","Cloud & DevOps",["GCP","Google Cloud"]), ("Docker","Cloud & DevOps",["Docker","Docker Compose","containerization","containers"]),
 ("Kubernetes","Cloud & DevOps",["Kubernetes","K8s"]), ("CI/CD","Cloud & DevOps",["CI/CD","CICD","GitHub Actions","Jenkins","GitLab CI"]),
 ("Git","Cloud & DevOps",["Git","GitHub","GitLab","version control"]), ("Linux","Cloud & DevOps",["Linux","Unix"]),
 ("Terraform","Cloud & DevOps",["Terraform"]), ("OpenShift","Cloud & DevOps",["OpenShift"]),
 # AI / ML
 ("Machine Learning","AI/ML",["Machine Learning","ML"]), ("Deep Learning","AI/ML",["Deep Learning","neural networks","ANN","CNN"]),
 ("NLP","AI/ML",["NLP","Natural Language Processing"]), ("Computer Vision","AI/ML",["Computer Vision","image processing"]),
 ("TensorFlow","AI/ML",["TensorFlow","Keras"]), ("PyTorch","AI/ML",["PyTorch"]),
 ("scikit-learn","AI/ML",["scikit-learn","sklearn"]), ("OpenCV","AI/ML",["OpenCV"]),
 ("Hugging Face","AI/ML",["Hugging Face","HuggingFace","Transformers"]), ("FAISS","AI/ML",["FAISS"]),
 ("LLMs","AI/ML",["LLM","LLMs","large language models"]), ("Generative AI","AI/ML",["Generative AI","GenAI","Gen AI"]),
 ("RAG","AI/ML",["RAG","retrieval augmented generation","retrieval-augmented generation"]),
 ("Prompt Engineering","AI/ML",["prompt engineering","prompting"]),
 ("OpenAI API","AI/ML",["OpenAI","GPT","ChatGPT","GPT-3.5"]), ("Gemini API","AI/ML",["Gemini"]),
 ("TF-IDF","AI/ML",["TF-IDF","TFIDF"]), ("Semantic Search","AI/ML",["semantic search","vector search","embeddings","vector database","vector databases"]),
 ("AI Agents","AI/ML",["AI agents","agentic","agentic workflows","voice agents","AI voice agents"]),
 ("OCR","AI/ML",["OCR","Tesseract"]), ("Chatbots","AI/ML",["chatbot","chatbots","conversational AI","watsonx"]),
 ("AI","AI/ML",["Artificial Intelligence","AI"]),
 # data
 ("Pandas","Data & Analytics",["Pandas"]), ("NumPy","Data & Analytics",["NumPy"]),
 ("Matplotlib","Data & Analytics",["Matplotlib","Seaborn"]), ("Power BI","Data & Analytics",["Power BI","PowerBI"]),
 ("Tableau","Data & Analytics",["Tableau"]), ("Excel","Data & Analytics",["Excel","MS Excel","Advanced Excel"]),
 ("Data Analysis","Data & Analytics",["data analysis","data analytics","analytics","EDA","exploratory data analysis"]),
 ("Data Visualization","Data & Analytics",["data visualization","data visualisation","dashboards","dashboard"]),
 ("ETL","Data & Analytics",["ETL","data pipelines","data pipeline"]), ("Spark","Data & Analytics",["Spark","PySpark"]),
 ("Statistics","Data & Analytics",["statistics","statistical"]),
 # geospatial
 ("Google Earth Engine","Geospatial",["Google Earth Engine","GEE"]), ("GIS","Geospatial",["GIS","geospatial","geo-spatial","remote sensing","satellite imagery","Sentinel-2","earth observation"]),
 ("Mapbox","Geospatial",["Mapbox","Leaflet","Google Maps API"]),
 # embedded / hardware
 ("Embedded Systems","Embedded & Hardware",["embedded","embedded systems","firmware","microcontroller","microcontrollers","device drivers","driver development"]),
 ("Raspberry Pi","Embedded & Hardware",["Raspberry Pi"]), ("Arduino","Embedded & Hardware",["Arduino"]),
 ("IoT","Embedded & Hardware",["IoT","Internet of Things"]), ("RTOS","Embedded & Hardware",["RTOS"]),
 ("Simulink","Embedded & Hardware",["Simulink"]), ("UART/I2C/SPI","Embedded & Hardware",["UART","I2C","SPI","CAN bus"]),
 ("GPS","Embedded & Hardware",["GPS","NMEA"]),
 # CS fundamentals / practice
 ("Data Structures & Algorithms","CS Fundamentals",["data structures","algorithms","DSA","problem solving","problem-solving"]),
 ("OOP","CS Fundamentals",["OOP","OOPs","object-oriented","object oriented"]),
 ("Operating Systems","CS Fundamentals",["operating systems","OS concepts"]), ("Computer Networks","CS Fundamentals",["computer networks","networking","TCP/IP"]),
 ("System Design","CS Fundamentals",["system design","low level design","high level design","LLD","HLD"]),
 ("Multithreading","CS Fundamentals",["multithreading","concurrency","multi-threading"]),
 ("Testing","Practices",["testing","unit testing","JUnit","pytest","Selenium","test automation","SDET","QA","integration testing"]),
 ("Debugging","Practices",["debugging","troubleshooting","root cause","debugged","debug","bug fixing","bug fixes","fixed bugs","fixing bugs"]), ("Agile","Practices",["Agile","Scrum","Kanban"]),
 ("Webhooks","Backend",["webhook","webhooks"]), ("Real-time Systems","Backend",["real-time","real time","live tracking"]),
 ("Admin Dashboards","Frontend",["admin dashboard","admin panel"]),
 ("Cloudinary","Cloud & DevOps",["Cloudinary"]), ("Clerk","Backend",["Clerk"]), ("Nodemailer","Backend",["Nodemailer"]),
]

CASE_SENSITIVE = {"C", "AI", "ML", "Go", "SPI", "SSO", "GEE", "JS", "QA", "Next", "Node", "Spring", "Express", "Shell"}

SKILLS: dict[str, dict] = {}
for canon, cat, aliases in _RAW:
    al = list(dict.fromkeys(([canon] if canon not in ("C", "Go") else []) + aliases))
    if canon == "C":
        al = ["C"]
    SKILLS[canon] = {"category": cat, "aliases": al}


def _pat(alias: str, cs: bool) -> re.Pattern:
    body = re.escape(alias).replace(r"\ ", r"[\s\-]+")
    return re.compile(r"(?<![A-Za-z0-9+#])" + body + r"(?![A-Za-z0-9+#]|\.\w)", 0 if cs else re.I)


PATTERNS: list[tuple[str, re.Pattern]] = []
for canon, info in SKILLS.items():
    for a in info["aliases"]:
        PATTERNS.append((canon, _pat(a, a in CASE_SENSITIVE)))

# "C" must not match inside "C/C++" as a lone "C"? It should (C/C++ means both) - keep.


def extract(text: str) -> dict[str, list[int]]:
    """canonical skill -> list of match start offsets."""
    out: dict[str, list[int]] = {}
    for canon, pat in PATTERNS:
        for m in pat.finditer(text):
            out.setdefault(canon, []).append(m.start())
    return out


def category(skill: str) -> str:
    return SKILLS.get(skill, {}).get("category", "Other")
