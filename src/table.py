def print_table_from_csv(csv_file):
    """
    Reads a CSV file and prints a pretty table using pandas and tabulate.
    """
    try:
        import pandas as pd
        from tabulate import tabulate
    except ImportError:
        print("Please install pandas and tabulate: pip install pandas tabulate")
        return

    df = pd.read_csv(csv_file)
    print(tabulate(df, headers='keys', tablefmt='pretty', showindex=False))