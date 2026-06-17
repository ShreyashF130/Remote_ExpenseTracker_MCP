from fastmcp import FastMCP
import aiosqlite # Using the modern library
import os
import asyncio

DB_PATH = os.path.join(os.path.dirname(__file__),"expenses.db")

mcp = FastMCP("Remote_ExpenseTracker")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as c:
        await c.execute("""
       CREATE TABLE IF NOT EXISTS expenses(
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  date TEXT NOT NULL,
                  amount REAL NOT NULL,
                  category TEXT NOT NULL,
                  subcategory TEXT DEFAULT '',
                  note TEXT DEFAULT ''
                  )
        """)
        await c.commit()
        
# We must run the async init_db function properly
asyncio.run(init_db())

@mcp.tool()
async def add_expenses(date: str, amount: float, category: str, subcategory: str = "", note: str = ""):
    '''Add expenses to database'''
    async with aiosqlite.connect(DB_PATH) as c:
        curr = await c.execute(
            "INSERT INTO expenses(date,amount,category,subcategory,note) VALUES (?,?,?,?,?)",
            (date,amount,category,subcategory,note)
        )
        await c.commit()
        return {"status":"ok","id":curr.lastrowid}
    
@mcp.tool()
async def list_expenses(start_date: str, end_date: str):
    '''List all the expenses from database'''
    async with aiosqlite.connect(DB_PATH) as c:
        c.row_factory = aiosqlite.Row # This makes it easy to return dictionaries
        async with c.execute("SELECT id,date,amount,category,subcategory,note FROM expenses WHERE date BETWEEN ? AND ? ORDER BY id ASC",(start_date,end_date)) as cur:
            rows = await cur.fetchall()
            return [dict(row) for row in rows]

@mcp.tool()
async def summarize(start_date: str, end_date: str, category: str = None):
    # category = optional
    async with aiosqlite.connect(DB_PATH) as c:
        c.row_factory = aiosqlite.Row
        query = (
            '''
       SELECT category,SUM(amount) AS total_amount
       FROM expenses
       WHERE date BETWEEN ? and ?
         '''
        )
        params = [start_date,end_date]
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " GROUP BY category ORDER BY category ASC"

        async with c.execute(query,params) as cur:
            rows = await cur.fetchall()
            return [dict(row) for row in rows]
    
# Now we want that claude will assign the categories and sub-categories according to our json file only:
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

@mcp.resource("expense://categories", mime_type="application/json")
async def categories():
    # Read fresh each time so you can edit the file without restarting
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()

if __name__ == "__main__":
    mcp.run(transport="http",host="0.0.0.0",port=8000)