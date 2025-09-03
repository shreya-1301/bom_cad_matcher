import streamlit as st
import tempfile
import os
from step_parser import parse_step_file, extract_step_components
from bom_parser import parse_bom_pdf, clean_bom_data
from matcher import match_components

def main():
    st.title("BOM to STEP Matcher")
    
    # File upload section
    st.header("Upload Files")
    bom_file = st.file_uploader("Upload BOM (PDF)", type=['pdf'])
    step_file = st.file_uploader("Upload STEP File", type=['step', 'stp'])
    
    if st.button("Run Matching"):
        if bom_file is not None and step_file is not None:
            with st.spinner("Processing files..."):
                try:
                    # Process BOM
                    bom_df = parse_bom_pdf(bom_file)
                    bom_df = clean_bom_data(bom_df)
                    
                    # Save STEP file temporarily
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.step') as tmp_step:
                        tmp_step.write(step_file.getvalue())
                        step_path = tmp_step.name
                    
                    # Process STEP
                    step_data = parse_step_file(step_path)
                    step_components = extract_step_components(step_data)
                    
                    # Match components
                    match_results = match_components(bom_df, step_components)
                    
                    # Display results
                    st.subheader("Matching Results")
                    st.dataframe(match_results)
                    
                    # Download button
                    csv = match_results.to_csv(index=False)
                    st.download_button(
                        label="Download Results as CSV",
                        data=csv,
                        file_name='matching_results.csv',
                        mime='text/csv'
                    )
                    
                    # Clean up
                    os.unlink(step_path)
                    
                except Exception as e:
                    st.error(f"Processing error: {str(e)}")
                    if 'step_path' in locals():
                        if os.path.exists(step_path):
                            os.unlink(step_path)
                finally:
                    if 'step_path' in locals() and os.path.exists(step_path):
                        os.unlink(step_path)
        else:
            st.warning("Please upload both BOM and STEP files")

if __name__ == "__main__":
    main()