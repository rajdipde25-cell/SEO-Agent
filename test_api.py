import httpx
import asyncio

async def test():
    # First login to get token
    async with httpx.AsyncClient() as client:
        # Create user
        try:
            res = await client.post("http://localhost:8000/api/auth/register", json={
                "email": "test422@example.com",
                "password": "password123",
                "full_name": "Test User"
            })
        except:
            pass
        
        # Login
        res = await client.post("http://localhost:8000/api/auth/login", data={
            "username": "test422@example.com",
            "password": "password123"
        })
        token = res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create Project
        res = await client.post("http://localhost:8000/api/websites/projects?name=Default%20Project", headers=headers)
        print("Project Create:", res.status_code, res.text)
        pid = res.json()["id"]
        
        # Create Website
        res = await client.post("http://localhost:8000/api/websites/", headers=headers, json={
            "project_id": pid,
            "name": "Test Web",
            "root_url": "https://example.com"
        })
        print("Website Create:", res.status_code, res.text)

if __name__ == "__main__":
    asyncio.run(test())
