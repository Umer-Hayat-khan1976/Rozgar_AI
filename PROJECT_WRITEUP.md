# RozgarAI: Agentic AI Employment Assistant

RozgarAI addresses a practical challenge faced by Pakistani students, fresh graduates and professionals: finding relevant work, understanding job requirements, presenting their experience effectively and keeping applications organised. Job information is spread across company websites and job boards, while many candidates need help interpreting vacancies and identifying skill gaps.

The system uses Streamlit for its interface and Google's Gemini API for natural-language reasoning and native function calling. When a user asks a question, Gemini can select from six Python tools: web-grounded job search, CV reading, CV document generation, job matching, career roadmap generation and application tracking. The agent executes selected functions, returns their results to Gemini and continues until a final response is ready. SQLite stores application records, while uploaded CV files and generated documents remain in local project folders.

RozgarAI demonstrates agentic behaviour because tool selection depends on the user's request rather than a fixed chatbot flow. For example, a job-search request triggers the search tool, while a CV comparison can require both CV extraction and the matching tool. The system reports tool activity and distinguishes verified source information from estimates. It does not fabricate qualifications or automatically submit applications.

The project can help job seekers spend less time switching between platforms and make better-informed decisions about their next career step. Its first version is designed as a local read-and-assist application, with privacy and user confirmation treated as important requirements.
