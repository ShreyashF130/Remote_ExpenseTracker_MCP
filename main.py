from fastmcp import FastMCP
import aiosqlite3  # sqlite3 -> aiosqlite3 for parallel user entry/using  i.e. for async work
import os

DB_PATH = os.path.join(os.path.dirname(__file__),"expenses.db")

mcp = FastMCP("Remote_ExpenseTracker")

async def init_db():
    with aiosqlite3.connect(DB_PATH) as c:
        c.execute("""
       CREATE TABLE IF NOT EXISTS expenses(
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  date TEXT NOT NULL,
                  amount REAL NOT NULL,
                  category TEXT NOT NULL,
                  subcategory TEXT DEFAULT '',
                  note TEXT DEFAULT ''
                  )
""")
        
init_db()


@mcp.tool()
async def add_expenses(date,amount,category,subcategory = "",note=""):
    '''Add expenses to database'''
    with aiosqlite3.connect(DB_PATH) as c:
        curr = c.execute(
            "INSERT INTO expenses(date,amount,category,subcategory,note) VALUES (?,?,?,?,?)",
            (date,amount,category,subcategory,note)
        )
        return {"status":"ok","id":curr.lastrowid}
    
@mcp.tool()
async def list_expenses(start_date,end_date):
    '''List all the expenses from database'''
    with aiosqlite3.connect(DB_PATH) as c:
        cur = c.execute("SELECT id,date,amount,category,subcategory,note FROM expenses WHERE date BETWEEN ? AND ? ORDER BY id ASC",(start_date,end_date))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols,r)) for r in cur.fetchall()]

@mcp.tool()
async def summarize(start_date,end_date,category = None):
    # category = optional
    with aiosqlite3.connetc(DB_PATH) as c:
        query = (
            '''
       SELECT category,SUM(amount) AS total_amount
       FROM expenses
       WHERE date BETWEEN ? and ?
         '''
        )
        params = [start_date,end_date]
        if category:
            query!="AND category = ?"
            params.append(category)
        query+="GROUP BY category ORDER BY category ASC"

        cur = c.execute(query,params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols,r)) for r in cur.fetchall()]
    


# Now we want that claude will assign the categories and sub-categories according to our json file only:
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")
@mcp.resource("expense://categories", mime_type="application/json")
async def categories():
    # Read fresh each time so you can edit the file without restarting
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()



if __name__ == "__main__":
    mcp.run(transport="http",host="0.0.0.0",port=8000)

