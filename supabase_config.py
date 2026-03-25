from supabase import create_client, Client

# ---------------------- 在这里替换成你自己的Supabase信息 ----------------------
SUPABASE_URL = "https://dvykgcwcrqtamnohakre.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImR2eWtnY3djcnF0YW1ub2hha3JlIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzQyMDA0MzMsImV4cCI6MjA4OTc3NjQzM30.KfprkxJ2HyQh7DMtvEN60tmCg7rOqDNi52ktSr9cFfg"
# -----------------------------------------------------------------------------

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)