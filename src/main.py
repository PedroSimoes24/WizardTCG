from agent import Agent
from table import print_table_from_csv

if __name__ == "__main__":
    
    agent = Agent("config.yaml")

    try:
        agent.login()
        agent.map_wishlists()
        agent.parse_sellers()
        agent.filter_cheaper()
        agent.write_to_csv("output.csv")
        print_table_from_csv("output.csv")

        input("Press Enter to cancel")


    finally:
        agent.driver.quit()

