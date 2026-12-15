// /api merge la backend: în docker-compose API_URL=http://backend:5000, local localhost.
module.exports = {
  '/api': {
    target: process.env.API_URL || 'http://localhost:5000',
  },
};
