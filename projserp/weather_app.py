import streamlit as st
import asyncio
from fastmcp import Client

# Set page configuration for a premium feel
st.set_page_config(
    page_title="SkyInsight | Weather Dashboard",
    page_icon="⛅",
    layout="centered"
)

# Custom CSS for a modern, professional look
st.markdown("""
<style>
    .main {
        background-color: #f0f2f6;
    }
    .stButton>button {
        background-color: #4CAF50;
        color: white;
        border-radius: 8px;
        padding: 10px 24px;
        border: none;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: 0.3s;
    }
    .stButton>button:hover {
        background-color: #45a049;
        box-shadow: 0 6px 8px rgba(0,0,0,0.15);
    }
    .weather-card {
        background-color: white;
        padding: 2rem;
        border-radius: 12px;
        box-shadow: 0 10px 20px rgba(0,0,0,0.05);
        border: 1px solid #e1e4e8;
        margin: 1rem 0;
    }
    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1a1a1a;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    .location-header {
        color: #333;
        font-weight: 600;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

# App Header
st.title("⛅ SkyInsight")
st.markdown("Fetch real-time weather data powered by your **MCP Weather Server**.")

# Input Field
city = st.text_input("Enter a city name:", "London")

async def fetch_weather(city_name):
    """Connects to the server.py MCP server and calls get_weather tool."""
    try:
        # Use our existing server.py as the tool source
        async with Client("server.py") as client:
            result = await client.call_tool("get_weather", {"city": city_name})
            return result
    except Exception as e:
        return f"Error: {e}"

# UI Action
if st.button("Get Weather Insights"):
    if city:
        with st.spinner(f"Connecting to Weather Server for {city}..."):
            # Execute the async function in the streamlit app
            result = asyncio.run(fetch_weather(city))
            
            if isinstance(result, str) and result.startswith("Error"):
                st.error(result)
            elif result:
                # Extract data from CallToolResult (which returns a list of contents)
                # In FastMCP, result is typically a CallToolResult
                data = result.content[0].text if hasattr(result, 'content') else str(result)
                
                # If it's a JSON string, try to parse or show directly
                # However, our tool returns a dictionary, so FastMCP will likely wrap it.
                # Let's assume result.content[0] contains the data.
                
                # Check for error in result
                if hasattr(result, 'is_error') and result.is_error:
                    st.error(f"Server Error: {result.content}")
                else:
                    # Successfully received data
                    # Let's clean up the data for display
                    # For demonstration, we'll try to parse the dict if it's there
                    import json
                    try:
                        # FastMCP tool results are often embedded in content list
                        # The tool returns a dictionary, which FastMCP serializes to JSON in TextContent
                        import json
                        raw_content = result.content[0].text
                        weather_info = json.loads(raw_content)
                        
                        # Displaying results in columns for a clean UI
                        st.markdown(f"<h2 class='location-header'>📍 Weather in {city}</h2>", unsafe_allow_html=True)
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.metric("Temperature", f"{weather_info['temperature_C']}°C")
                        with col2:
                            st.metric("Humidity", f"{weather_info['humidity']}%")
                        with col3:
                            st.metric("Conditions", weather_info['weather'])
                            
                        # Additional details in a nice card
                        st.markdown("<div class='weather-card'>", unsafe_allow_html=True)
                        st.info(f"Summary: Currently {weather_info['weather']} in {city} with a temperature of {weather_info['temperature_C']}°C.")
                        st.markdown("</div>", unsafe_allow_html=True)
                        
                    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
                        # Fallback to direct output if parsing fails
                        st.write("Full Response:", result)
    else:
        st.warning("Please enter a city name first!")

# Footer
st.markdown("---")
st.caption("Powered by FastMCP, Streamlit, and wttr.in")
