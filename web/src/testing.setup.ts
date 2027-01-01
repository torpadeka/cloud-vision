import { configure } from '@testing-library/react';

// The default of one second is too short for a whole page while every core is busy with other tests.
configure({ asyncUtilTimeout: 5000 });
