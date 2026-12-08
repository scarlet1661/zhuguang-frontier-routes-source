import os
if os.environ.get('WAYFARER_TRIAL280')=='MAIN280':
    from readonly import install
    install()
