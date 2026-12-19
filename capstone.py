import streamlit as st
import pandas as pd
import numpy as np

# Set up the page and the title
st.set_page_config(page_title = "COVID-19 Data Explorer", page_icon = ":material/monitoring:", layout = "wide")
st.title(":material/monitoring: COVID-19 Data Explorer")
st.markdown(":blue-badge[Data: JHU CSSE] :green-badge[Jan 22, 2020 to Mar 9, 2023] :orange-badge[201 countries and regions]")
st.divider()
# Set the page form
country_area = st.container()
date_area = st.container()
chart_col, option_col = st.columns([4, 1])

# Let user can chose the data by themselves
datatype = option_col.radio('Select data', ['Confirmed', 'Deaths', 'Recovered'])
folder = 'https://raw.githubusercontent.com/CSSEGISandData/COVID-19/refs/heads/master/csse_covid_19_data/csse_covid_19_time_series/'
if datatype == 'Confirmed':
    url = folder + 'time_series_covid19_confirmed_global.csv'
elif datatype == 'Deaths':
    url = folder + 'time_series_covid19_deaths_global.csv'
else:
    url = folder + 'time_series_covid19_recovered_global.csv'

df = pd.read_csv(url)
# Remove the columns not used
df = df.drop(['Province/State', 'Lat', 'Long'], axis = 1)

# Add up the case counts for each country on each date
country_df = df.groupby('Country/Region').sum()
# Recovered data ended on August 4, 2021, and 0 means no data was reported
if datatype == 'Recovered':
    country_df = country_df.loc[:, '1/22/20':'8/4/21']
    country_df = country_df.replace(0, np.nan)
    chart_col.write("Recovered data ended on August 4, 2021.")
    
# Get the country list
countries = list(country_df.index)
selected = country_area.multiselect("Select countries", countries, default = ['US'])

# Keep only the selected countries
selected_df = country_df.loc[selected]

# Switch rows and columns so each row is one date
selected_df = selected_df.T

# Tell the user which countries did not report or stopped early
if datatype == 'Recovered':
    for country in selected:
        counts = selected_df[country].dropna()
        if len(counts) == 0:
            chart_col.write(f"{country} did not report recovered cases.")
        elif counts.index[-1] != '8/4/21':
            chart_col.write(f"{country} stopped reporting recovered cases after {counts.index[-1]}.")

# Convert the index to dates
selected_df.index= pd.to_datetime(selected_df.index, format = '%m/%d/%y')

# Let the user choose cumulative or daily cases
case_type = option_col.radio('Select case type', ['Cumulative', 'Daily'])

# Daily cases are today's total minus the previous day's total
plot_df = selected_df.copy()
if case_type == 'Daily':
    for country in selected:
        cases= list(selected_df[country])
        daily = [None]
        for i in range(1, len(cases)):
            daily.append(cases[i] - cases[i - 1])
        plot_df[country] = daily

# Find the dates where at least one selected country has data
has_data = selected_df.dropna(how = 'all')

# Plot the data for the selected countries
if len(selected) == 0:
    chart_col.write("Please select at least one country.")
elif len(has_data) == 0:
    chart_col.write("There is no data for the selected countries.")
else:# Let the user choose a time range that has data
    first_date = has_data.index[0]
    last_date =has_data.index[-1]
    start_col, end_col = date_area.columns(2)
    start = start_col.date_input('Start date', first_date, min_value = first_date, max_value = last_date)
    end = end_col.date_input('End date', last_date, min_value = first_date, max_value = last_date)
    
    # Keep only the dates in the time range
    plot_df = plot_df.loc[pd.to_datetime(start):pd.to_datetime(end)]

    if start > end:
        chart_col.write("The start date must be before the end date.")
    elif len(plot_df.dropna(how = 'all')) == 0:
        chart_col.write("No data are available for the selected dates.")
    elif start == end:# One date cannot make a line, so show a table for that date
        day_df = plot_df.T
        day_df.columns = [f"{case_type} {datatype} on {start}"]
        chart_col.write(day_df)
    else:
        chart_col.line_chart(plot_df, y_label = f"{case_type} {datatype}")